"""Count allocations by size and observe scans inside each allocation's lifetime."""
import argparse
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
runner = runpy.run_path(str(HERE / "run-cfra.py"))
sha = runner["IMPORTER"]["sha256"]


def require(value):
    if not value:
        raise ValueError("Inconsistent diagnostic")


def replay(lines, target, capacity):
    live, spare = {}, []
    alloc = matched = scanned = reused = scan_hits = hits = peak = 0
    used = 0
    for line in lines:
        op, ptr, amount = line.split()
        size = int(amount)
        if op == "ALLOC":
            require(ptr not in live and size > 0)
            hit = size in spare
            if hit:
                spare.remove(size)
                hits += 1
                reused += size == target
            live[ptr] = [size, hit, False]
            alloc += 1
            matched += size == target
            used += size
        elif op == "SCAN":
            require(live[ptr][0] >= size and size == target)
            if live[ptr][0] == target and not live[ptr][2]:
                scanned += 1
                scan_hits += live[ptr][1]
            live[ptr][2] = True
        else:
            require(op == "FREE")
            size = live.pop(ptr)[0]
            used -= size
            if capacity and size <= (1 << 20):
                while len(spare) >= capacity or sum(spare) + size > (1 << 20):
                    spare.pop(0)
                spare.append(size)
        peak = max(peak, used + sum(spare))
    require(not live and not used and scanned)
    return dict(alloc=alloc, matched=matched, scanned=scanned, hits=hits,
                target_hits=reused, scanned_hits=scan_hits, peak=peak)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    lib = args.baseline.resolve() / "cuBool/cubool/libcubool.so"
    exe = args.baseline.resolve() / "cfra"
    shim = args.out.resolve() / "trace.so"
    digests = [line.split()[0] for line in (HERE / "row-scan-installed.sha256").read_text().splitlines()]
    require([sha(exe), sha(lib)] == digests)
    env = dict(os.environ, LD_LIBRARY_PATH=str(lib.parent), LD_PRELOAD=str(shim))
    require(f"libcubool.so => {lib} " in subprocess.check_output(["ldd", exe], text=True, env=env))
    prior = {r["graph"]: r for r in map(json.loads, (HERE / "row-scan-buffer.jsonl").read_text().splitlines())}
    for line in (HERE / "row-scan-profile.jsonl").read_text().splitlines():
        task = json.loads(line)
        g = task["graph"]
        folder = args.out / g
        folder.mkdir()
        with TemporaryDirectory() as work:
            params, expected, inputs = runner["prepare"](g, Path(work), task["grammar"])
            require(inputs == task["inputs"])
            with (folder / "stderr").open("w") as err, (folder / "stdout").open("w") as out:
                subprocess.run([exe, *params, "--algo", "incremental"], env=env,
                               check=True, stdout=out, stderr=err, timeout=1200)
        stdout = (folder / "stdout").read_text()
        require(int(re.search(r"^#SEdges: (\d+)", stdout, re.M)[1]) == expected)
        vertices = int(re.search(r"^Graph: (\d+) vertices", stdout, re.M)[1])
        require(vertices == prior[g]["vertices"])
        lines = (folder / "stderr").read_text().splitlines()
        results = {n: replay(lines, 4 * (vertices + 1), n) for n in (0, 1, 4, 16, 64)}
        print(json.dumps(dict(graph=g, pairs=expected, variants=results, old_count=prior[g]["cudaMalloc"]["calls"],
                              shim=sha(shim), inputs=inputs, trace=sha(folder / "stderr"))), flush=True)


if __name__ == "__main__":
    main()
