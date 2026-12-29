from pathlib import Path
import pandas as pd

print("=== SIGNAL FILES ===")
files = [
    "eurusd_mt5_d1.csv",
    "eurusd_features.csv",
    "eurusd_week13_signals.csv",
    "sentiment_daily.csv",
    "sentiment_by_day.csv",
]

for name in files:
    path = Path("data") / name
    print("\n---", name)
    if not path.exists():
        print("MISSING")
        continue
    df = pd.read_csv(path)
    print("rows:", len(df))
    print("columns:", list(df.columns))
    print(df.tail(2).to_string(index=False, max_colwidth=30))

print("\n=== WHO WRITES CSV FILES ===")
for week in ["week12", "week13", "week14"]:
    for script in sorted(Path(week).rglob("*.py")):
        lines = script.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, start=1):
            if "to_csv" in line:
                print(f"{script.as_posix()}:{number}: {line.strip()}")
