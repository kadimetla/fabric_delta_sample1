"""Run bronze -> silver -> gold in order (what a Fabric pipeline would do).

    uv run medallion/make_sample_data.py   # drop a batch of sample files
    uv run medallion/run_all.py
"""

import runpy
from pathlib import Path

HERE = Path(__file__).parent

for step in ["nb_bronze.py", "nb_silver.py", "nb_gold.py"]:
    print(f"\n=== {step} ===")
    runpy.run_path(str(HERE / step), run_name="__main__")
