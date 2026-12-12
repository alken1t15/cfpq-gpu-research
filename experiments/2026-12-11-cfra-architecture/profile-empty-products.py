"""Count empty Boolean SpGEMMs from the six row-bits diagnostic traces, offline."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sqlite3

HERE = Path(__file__).resolve().parent
REFERENCE = HERE / "checkpoint-to-row-bits-profile.jsonl"

# Each nonempty product counts and emits the same set of row bins. The largest
# bin reuses the hash table instead of launching a separate fill_nz kernel.
COUNT = {"count_nz_pwarp_row": "short", "count_nz_block_row": "block",
         "count_nz_block_row_large": "large"}
FILL = {"fill_nz_pwarp_row": "short", "fill_nz_block_row": "block",
        "filter_hash_table": "large"}


def require(test, message):
    if not test:
        raise ValueError(message)


def events(db, *, timed=False):
    [(start, end)] = db.execute("""
        SELECT n.start, n.end FROM NVTX_EVENTS n LEFT JOIN StringIds s ON s.id=n.textId
        WHERE coalesce(n.text,s.value)='CFRA solve' AND n.end IS NOT NULL
    """)
    names = dict(db.execute("SELECT id,value FROM StringIds"))
    classifiers = {i for i, name in names.items() if "kernel_call_impl" in name
                   and "count_nz_functor_t" in name and "::classify" in name}
    # Single submitting thread. Use host launch order even when bins run in
    # different streams. Other copies of the same size need not be counters.
    rows = db.execute("""
        SELECT k.shortName,k.demangledName,0,k.end-k.start,r.start,k.gridX,r.globalTid
        FROM CUPTI_ACTIVITY_KIND_KERNEL k
        LEFT JOIN CUPTI_ACTIVITY_KIND_RUNTIME r ON r.correlationId=k.correlationId
        WHERE k.start>=? AND k.end<=?
        UNION ALL
        SELECT NULL,NULL,m.bytes,r.end-r.start,r.start,NULL,r.globalTid
        FROM CUPTI_ACTIVITY_KIND_MEMCPY m
        JOIN ENUM_CUDA_MEMCPY_OPER e ON e.id=m.copyKind
        JOIN CUPTI_ACTIVITY_KIND_RUNTIME r ON r.correlationId=m.correlationId
        WHERE e.label='Device-to-Host' AND m.start>=? AND m.end<=?
          AND m.bytes BETWEEN 36 AND 576 AND m.bytes%36=0
        ORDER BY 5
    """, (start, end, start, end))
    submitter = None
    for short, full, size, duration, launch, blocks, thread in rows:
        require(thread is not None, "Missing runtime launch")
        if submitter is None:
            submitter = thread
        require(thread == submitter, "Multiple submission threads")
        if size:
            event = "copy", size, duration
        elif full in classifiers:
            event = "prepare", blocks, duration
        elif names[short] in COUNT:
            event = "count", COUNT[names[short]], duration
        elif names[short] in FILL:
            event = "fill", FILL[names[short]], duration
        else:
            continue
        yield (launch, event) if timed else event


def products(stream):
    """Emit (batch width, empty products, classify GPU ns, counter API ns, max blocks)."""
    width = classify_ns = nonempty = max_blocks = 0
    copy_ns = None
    pending = Counter()
    for kind, value, duration in stream:
        if kind == "prepare":
            if copy_ns is not None:
                require(not pending, "Missing fill before next group")
                yield width, width - nonempty, classify_ns, copy_ns, max_blocks
                width = classify_ns = nonempty = max_blocks = 0
                copy_ns = None
            max_blocks = max(max_blocks, value)
            width += 1
            classify_ns += duration
        elif kind == "copy":
            if width and copy_ns is None:
                require(value == 36 * width, "Unexpected readback size")
                copy_ns = duration
        elif kind == "count":
            require(copy_ns is not None, "Missing counter readback")
            if not pending:
                nonempty += 1
                require(nonempty <= width, "Excess count groups")
            pending[value] += 1
        else:
            require(pending[value] > 0, "Unmatched output kernel")
            pending.subtract([value])
            if not pending[value]:
                del pending[value]
    require(not pending and copy_ns is not None, "Incomplete final group")
    yield width, width - nonempty, classify_ns, copy_ns, max_blocks


def analyze(path, reference):
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
        groups = list(products(events(db)))
    sizes = Counter(36 * width for width, *_ in groups)
    expected = {int(k): v for k, v in reference["bin_counter_copies_by_size"].items()}
    require(sizes == expected, "Counter histogram differs from original profile")
    require(sum(n for n, *_ in groups) == reference["classify_kernels"]["launches"],
            "Classification count mismatch")
    require(sum(gpu for _, _, gpu, _, _ in groups) == reference["classify_kernels"]["ns"],
            "Classification duration mismatch")
    api = reference["bin_counter_copy_runtime"]
    require(sum(cpu for *_, cpu, _ in groups) == sum(v["ns"] for v in api.values()),
            "Readback API duration mismatch")
    result = {}
    for label, batched in (("single", False), ("batch", True)):
        selected = [g for g in groups if (g[0] > 1) == batched]
        empty = [g for g in selected if g[0] == g[1]]
        result[label] = dict(products=sum(g[0] for g in selected),
                             empty_products=sum(g[1] for g in selected),
                             groups=len(selected), all_empty_groups=len(empty),
                             all_empty_classify_gpu_ns=sum(g[2] for g in empty),
                             all_empty_readback_host_api_ns=sum(g[3] for g in empty))
    # classify uses 128 threads, four per item. Sparse-left has <=2048
    # entries, so a grid larger than 64 blocks necessarily scans every row.
    full = [g for g in groups if g[4] > 64]
    require(all(g[0] == 1 for g in full), "Unexpected large batch grid")
    # Incremental uses square matrices with one fixed graph dimension. Observing
    # a full grid >64 excludes the full-row path on all smaller grids here.
    grids = {g[4] for g in full}
    require(len(grids) == 1, "Cannot identify sparse-left path by grid size")
    result["full_grid_blocks"] = grids.pop()
    small = [g for g in groups if g[0] == 1 and g[4] <= 64]
    s = len(small)
    phases = 2 * reference["iterations"]
    result["sparse_single"] = dict(
        products=s, empty_products=sum(g[1] for g in small),
        classify_gpu_ns=sum(g[2] for g in small),
        readback_host_api_ns=sum(g[3] for g in small),
        phases=phases,
        # Planning bound, conditional on successful grouping. No prediction
        # of runtime. Sum ceil(s_i/16) over phases, sum s_i = s.
        mixed_groups_upper_bound=min(s, (s + 15 * phases) // 16))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path)
    args = parser.parse_args()
    for line in REFERENCE.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        path = args.profile / row["graph"] / "candidate" / "cuda.sqlite"
        result = analyze(path, row["variants"]["candidate"])
        with path.open("rb") as f:
            sha = hashlib.file_digest(f, "sha256").hexdigest()
        print(json.dumps(dict(graph=row["graph"], sqlite_sha256=sha, **result)))


if __name__ == "__main__":
    main()
