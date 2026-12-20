"""Re-creates every number, table and figure used in the report, slides and poster (about 2 minutes).

    python run_benchmarks.py
"""

import subprocess
import sys

STEPS = ["bench_irrigation.py", "bench_robustness.py", "bench_land.py", "bench_csp.py", "make_figures.py"]

for step in STEPS:
    print(f"\n### {step}")
    subprocess.run([sys.executable, f"benchmarks/{step}"], check=True)
print("\nDone. Results are in results/, figures in figures/.")
