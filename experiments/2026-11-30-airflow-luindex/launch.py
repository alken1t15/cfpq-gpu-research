from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[2]
result = subprocess.run([
    "bash", "experiments/2026-11-30-airflow-luindex/run.sh",
    "data/flpq-all/airflow-luindex-night",
], cwd=root)
output = root / "data/flpq-all/airflow-luindex-night"
if (output / "summary.csv").is_file():
    plot = subprocess.run([sys.executable, str(Path(__file__).with_name("plot.py")), str(output)], cwd=root)
    raise SystemExit(result.returncode or plot.returncode)
raise SystemExit(result.returncode)
