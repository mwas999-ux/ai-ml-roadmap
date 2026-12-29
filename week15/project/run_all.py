import shutil
import subprocess
import sys
from pathlib import Path

NEEDED = [
    "data/eurusd_mt5_d1.csv",  # week13/day2
    "data/eurusd_week13_signals.csv",  # week13/day3 (XGBoost votes)
    "data/sentiment_by_day.csv",
]  # week14/project/signals.py
STEPS = [
    "week15/day1/day1b.py",
    "week15/day1/engine.py",
    "week15/day2/day2.py",
    "week15/day3/day3.py",
    "week15/day4/day4.py",
]

missing = [f for f in NEEDED if not Path(f).exists()]
if missing:
    sys.exit(f"Missing files: {missing}")

for step in STEPS:
    print(f"\n##### {step}", flush=True)
    subprocess.run([sys.executable, step], check=True)

shutil.copy("week15/day3/equity.png", "week15/project/equity.png")
print("\nPipeline finished.")
