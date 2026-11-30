import ctypes
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[2]
state = ctypes.windll.kernel32.SetThreadExecutionState
state.restype = ctypes.c_uint
if not state(0x80000001):
    print("Could not prevent automatic sleep", file=sys.stderr)
try:
    result = subprocess.run([
        "wsl.exe", "-d", "Ubuntu", "--", "bash",
        "experiments/2026-11-30-airflow-luindex/run.sh",
        "data/flpq-all/airflow-luindex-night",
    ], cwd=root)
finally:
    state(0x80000000)
raise SystemExit(result.returncode)
