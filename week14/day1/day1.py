"""Week 14 Day 1: do Fed announcement days move EUR/USD more than other days?"""

import numpy as np
import pandas as pd

PIP = 0.0001

# Fed decision dates (second day of each meeting), from federalreserve.gov
FED_DAYS = """
2021-01-27 2021-03-17 2021-04-28 2021-06-16 2021-07-28 2021-09-22 2021-11-03 2021-12-15
2022-01-26 2022-03-16 2022-05-04 2022-06-15 2022-07-27 2022-09-21 2022-11-02 2022-12-14
2023-02-01 2023-03-22 2023-05-03 2023-06-14 2023-07-26 2023-09-20 2023-11-01 2023-12-13
2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18 2024-11-07 2024-12-18
2025-01-29 2025-03-19 2025-05-07 2025-06-18 2025-07-30 2025-09-17 2025-10-29 2025-12-10
2026-01-28 2026-03-18 2026-04-29 2026-06-17 2026-07-29 2026-09-16 2026-10-28 2026-12-09
""".split()

df = pd.read_csv("data/eurusd_mt5_d1.csv", index_col="Date", parse_dates=True)
df["range_pips"] = (df["High"] - df["Low"]) / PIP  # how far price travelled
df["move_pips"] = (df["Close"] - df["Open"]) / PIP  # where it ended up

is_fed = df.index.normalize().isin(pd.to_datetime(FED_DAYS))
fed, other = df[is_fed], df[~is_fed]

print(f"Days in file: {len(df)} ({df.index[0].date()} to {df.index[-1].date()})")
print(f"Fed days found: {len(fed)}, other days: {len(other)}\n")

table = pd.DataFrame(
    {
        name: {
            "typical range (pips)": part["range_pips"].median(),
            "typical open-to-close (pips)": part["move_pips"].abs().median(),
            "closed up (%)": (part["move_pips"] > 0).mean() * 100,
        }
        for name, part in [("Fed days", fed), ("Other days", other)]
    }
)
print(table.round(1).to_string())

# Luck check: pick the same number of random days 10,000 times
rng = np.random.default_rng(42)
ranges = df["range_pips"].to_numpy()
real = fed["range_pips"].median()
luck = sum(
    np.median(rng.choice(ranges, size=len(fed), replace=False)) >= real
    for _ in range(10_000)
)
print(f"\nRandom days with a range this big: {luck} of 10,000")

print("\nLast 6 Fed days:")
print(fed[["range_pips", "move_pips"]].tail(6).round(1).to_string())
