"""Summarize repeated products within delta phases in a saved CFRA census."""
import argparse
from collections import Counter
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("census", type=Path)
    args = parser.parse_args()
    census = args.census
    print(json.dumps({"build": json.loads((census / "manifest.json").read_text())}))
    for row in map(json.loads, (census / "results.jsonl").read_text().splitlines()):
        graph = row["graph"]
        counts = Counter()
        outputs = set()
        calls = repeated_ns = repeated_to_same_output = total_ns = 0
        with (census / graph / "stderr").open() as stream:
            for line in stream:
                if not line.startswith("CFRA_BATCH;"):
                    continue
                _, iteration, phase, out, left, right, _, _, ns = line.rstrip().split(";")
                product = iteration, phase, left, right
                output = *product, out
                duration = int(ns)
                calls += 1
                total_ns += duration
                if counts[product]:
                    repeated_ns += duration
                if output in outputs:
                    repeated_to_same_output += 1
                counts[product] += 1
                outputs.add(output)
        if calls != row["calls"] or total_ns != row["elapsed_api_ns"]:
            raise ValueError(f"Census does not match raw records for {graph}")
        extra = calls - len(counts)
        if extra != row["repeated_products"] or repeated_to_same_output != row["repeated_to_same_output"]:
            raise ValueError(f"Different repeated product counts for {graph}")
        print(json.dumps(dict(graph=graph, calls=calls, repeated_calls=extra, total_mxm_api_ns=total_ns,
                              repeated_mxm_api_ns=repeated_ns, same_output=repeated_to_same_output,
                              multiplicities=dict(sorted(Counter(counts.values()).items())),
                              inputs=row["inputs"])))


if __name__ == "__main__":
    main()
