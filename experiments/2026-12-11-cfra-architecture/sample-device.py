"""Sample device-wide VRAM, clocks and utilization alongside the active CFRA process."""

from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys


def active_solvers():
    for path in Path("/proc").glob("[0-9]*/cmdline"):
        try:
            argv = path.read_bytes().decode(errors="replace").strip("\0").split("\0")
            if Path(argv[0]).name != "cfra" or "--graph" not in argv:
                continue
            status = (path.parent / "status").read_text().splitlines()
            peak = next((int(line.split()[1]) for line in status if line.startswith("VmHWM:")), None)
            yield dict(pid=int(path.parent.name), binary=argv[0], graph=argv[argv.index("--graph") + 1],
                       mode=argv[argv.index("--algo") + 1], rss_hwm_kib=peak)
        except (FileNotFoundError, PermissionError, ProcessLookupError):
            continue


def main():
    folder = Path(sys.argv[1])
    command = ["nvidia-smi", "--query-gpu=memory.used,clocks.current.sm,utilization.gpu,temperature.gpu",
               "--format=csv,noheader,nounits", "--loop-ms=2000"]
    with (folder / "device-samples.jsonl").open("x", buffering=1) as log:
        with subprocess.Popen(command, stdout=subprocess.PIPE, text=True) as monitor:
            try:
                for line in monitor.stdout:
                    if (folder / "resume-finished.txt").exists():
                        break
                    fields = [value.strip() for value in line.split(",")]
                    if len(fields) != 4:
                        continue
                    row = dict(time=datetime.now(timezone.utc).isoformat(), device_mib=fields[0],
                               sm_mhz=fields[1], utilization=fields[2], temperature_c=fields[3],
                               processes=list(active_solvers()))
                    print(json.dumps(row), file=log)
            finally:
                monitor.terminate()


if __name__ == "__main__":
    main()
