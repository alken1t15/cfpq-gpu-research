"""Identify merge temporaries in Nsight traces by their launch and allocation sequence."""
import argparse
from bisect import bisect_right
from collections import Counter
import hashlib
import json
from pathlib import Path
import sqlite3


def require(condition, label):
    if not condition:
        raise ValueError(label)


def activity(db):
    intervals = []
    for kind in ("KERNEL", "MEMCPY", "MEMSET"):
        intervals.extend(db.execute("SELECT start,end FROM CUPTI_ACTIVITY_KIND_" + kind))
    starts, ends, prefix = [], [], [0]
    for a, b in sorted(intervals):
        if ends and ends[-1] >= a:
            ends[-1] = max(b, ends[-1])
        else:
            starts.append(a)
            ends.append(b)
    for a, b in zip(starts, ends):
        prefix.append(prefix[-1] + b - a)

    def integral(t):
        k = bisect_right(ends, t)
        return prefix[k] + (max(0, t - starts[k]) if k < len(starts) else 0)

    return lambda a, b: integral(b) - integral(a)


def analyze(path, metrics):
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
        busy = activity(db)
        allocations, live, frees = [], {}, {}
        for start, end, size, ptr, op in db.execute("""
            SELECT r.start,r.end,m.bytes,m.address,m.memoryOperationType
            FROM CUDA_GPU_MEMORY_USAGE_EVENTS m JOIN CUPTI_ACTIVITY_KIND_RUNTIME r USING(correlationId)
            JOIN StringIds s ON s.id=r.nameId
            WHERE s.value GLOB 'cudaMalloc_*' OR s.value GLOB 'cudaFree_*'
            ORDER BY r.start
        """):
            if op == 0:
                require(ptr not in live, "overlapping allocations")
                live[ptr] = len(allocations)
                allocations.append((start, end, size))
            else:
                index = live.pop(ptr)
                require(allocations[index][2] == size, "free size")
                frees[index] = (start, end)
        require(not live, "unmatched frees")
        begins = [a for a, _, _ in allocations]
        copies = [t for t, in db.execute("""
            SELECT r.start FROM CUPTI_ACTIVITY_KIND_MEMCPY m
            JOIN CUPTI_ACTIVITY_KIND_RUNTIME r USING(correlationId)
            JOIN ENUM_CUDA_MEMCPY_OPER e ON e.id=m.copyKind
            WHERE e.label='Device-to-Host' AND m.bytes=24 ORDER BY r.start
        """)]
        launches = list(db.execute("""
            SELECT r.start,s.value,k.blockX FROM CUPTI_ACTIVITY_KIND_KERNEL k
            JOIN CUPTI_ACTIVITY_KIND_RUNTIME r USING(correlationId)
            JOIN StringIds s ON s.id=k.shortName
            WHERE s.value IN ('merge_path_count','merge_path_fill','mergeSmallRows') ORDER BY r.start
        """))
    groups = {}
    direct = 0
    for t, name, block in launches:
        if name == "mergeSmallRows":
            direct += 1
            continue
        i = bisect_right(begins, t) - 1
        if name == "merge_path_count":
            require(i >= 3 and allocations[i-3][2] == 24 and allocations[i-2][2]+4 == allocations[i][2],
                    f"metadata or permutation at {t}")
            require(bisect_right(copies, begins[i]) - bisect_right(copies, begins[i-1]) == 1, "D2H")
            require(frees[i-1][1] <= begins[i] < frees[i-2][0] and t < frees[i-3][0], "lifetimes")
            info = groups.setdefault(i, [[], [], 0])
            info[0].append(block)
        else:
            info = groups[i-2]
            info[1].append(block)
            info[2] = allocations[i][2] // 4
    require(all(a == b and n > 0 for a,b,n in groups.values()), "unmatched merge kernels")
    require(direct % 2 == 0, "missing direct kernel")
    out = dict(merge_groups=len(groups), direct_groups=direct//2, allocations=len(allocations))
    for label, key in (("cudaMalloc", "malloc"), ("cudaFree", "free")):
        ref, = (m for name, m in metrics["memory_and_sync_api"].items() if name.startswith(label+"_"))
        require(ref["calls"] == len(allocations), label)
        out[key+"_ns"] = ref["ns"]
    out["free_gpu_overlap_ns"] = sum(busy(a,b) for a,b in frees.values())
    out["counts_by_output_limit"] = {n: sum(c <= n for _,_,c in groups.values())
                                     for n in (256, 512, 1024, 2048, 4096, 8192, 16384)}
    out["roles"] = {}
    for role, step in (("metadata", 3), ("permutation", 2), ("bin_scan", 1)):
        indices = [i-step for i in groups]
        out["roles"][role] = dict(
            sizes=dict(Counter(allocations[j][2] for j in indices)),
            malloc_ns=sum(allocations[j][1]-allocations[j][0] for j in indices),
            free_ns=sum(frees[j][1]-frees[j][0] for j in indices),
            free_gpu_overlap_ns=sum(busy(*frees[j]) for j in indices),
            lifetime_ns=sum(frees[j][0]-allocations[j][1] for j in indices))
    with path.open("rb") as stream:
        out["sqlite_sha256"] = hashlib.file_digest(stream, "sha256").hexdigest()
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path)
    parser.add_argument("--sides", nargs="+", default=["baseline", "candidate"])
    args = parser.parse_args()
    for line in (args.profile / "results.jsonl").read_text().splitlines():
        row = json.loads(line)
        g = row["graph"]
        result = {k: analyze(args.profile / g / k / "cuda.sqlite", row["variants"][k])
                  for k in args.sides}
        print(json.dumps(dict(graph=g, variants=result)), flush=True)


if __name__ == "__main__":
    main()
