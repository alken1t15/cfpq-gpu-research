"""Classify serialized SpGEMM calls by the count kernels in an Nsight trace."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sqlite3


def summarize(database):
    with sqlite3.connect(f"file:{database.resolve()}?mode=ro", uri=True) as db:
        names = db.execute("SELECT id,value FROM StringIds WHERE value LIKE '%count_nz%'")
        tags = {}
        for identifier, name in names:
            if name.startswith("void nsparse::util::detail::kernel_call_impl<nsparse::count_nz_functor_t"):
                tags[identifier] = "estimate" if name.endswith("::[lambda() (instance 1)]>(T1)") else "offset"
            elif name.startswith("void nsparse::count_nz_pwarp_row"):
                tags[identifier] = "short"
            elif name.startswith("void nsparse::count_nz_block_row"):
                tags[identifier] = "large"
            elif "ParallelForAgent" in name and "::[lambda(unsigned int) (instance 1)]" in name:
                tags[identifier] = "permutation"
        parameters = ",".join("?" for _ in tags)
        events = db.execute(f"""
            SELECT demangledName,start,end FROM CUPTI_ACTIVITY_KIND_KERNEL
            WHERE demangledName IN ({parameters}) ORDER BY start
        """, tuple(tags))
        calls = Counter()
        kernels = Counter()
        durations = Counter()
        group = None
        for identifier, start, end in events:
            tag = tags[identifier]
            kernels[tag] += 1
            durations[tag] += end - start
            if tag == "estimate":
                if group is not None:
                    calls[group] += 1
                group = "empty"
            elif tag == "large":
                group = "with_large_rows"
            elif tag == "short" and group == "empty":
                group = "short_rows_only"
        if group is not None:
            calls[group] += 1
        if not kernels["estimate"] or sum(calls.values()) != kernels["estimate"]:
            raise ValueError(f"Incomplete SpGEMM marker stream in {database}")
        return dict(classes=dict(calls), kernel_calls=dict(kernels), kernel_ns=dict(durations))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("databases", nargs="+", type=Path)
    args = parser.parse_args()
    report = {path.parent.name: summarize(path) for path in args.databases}
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
