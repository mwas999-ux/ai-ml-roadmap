"""CRT side test, step 2: find plain CRT setups on 1H (no trend filter yet)."""

import pandas as pd

# 1H candle must CLOSE between 09:00 and 17:00 server time
# (same as 10:00-18:00 EAT, or 09:00-17:00 EAT in US summer)
FIRST_CLOSE, LAST_CLOSE = 9, 17

df = pd.read_csv("data/eurusd_crt_h1.csv", parse_dates=["server_time"])

found = []
for i in range(1, len(df)):
    rng, sweep = df.iloc[i - 1], df.iloc[i]
    if sweep.server_time - rng.server_time != pd.Timedelta(hours=1):
        continue  # not two candles in a row
    close_hour = (sweep.server_time + pd.Timedelta(hours=1)).hour
    if not FIRST_CLOSE <= close_hour <= LAST_CLOSE:
        continue
    if not rng.low < sweep.close < rng.high:
        continue  # must close back inside the range
    took_low = sweep.low < rng.low
    took_high = sweep.high > rng.high
    if took_low == took_high:
        continue  # swept neither side, or both
    found.append(
        {
            "sweep_time": sweep.server_time,
            "side": "BUY" if took_low else "SELL",
            "range_high": rng.high,
            "range_low": rng.low,
            "sweep_extreme": sweep.low if took_low else sweep.high,
            "sweep_close": sweep.close,
        }
    )

setups = pd.DataFrame(found)
setups.to_csv("data/eurusd_crt_setups.csv", index=False)

days = df.server_time.dt.date.nunique()
print(f"1H setups: {len(setups)} over {days} trading days")
print(setups.side.value_counts().to_string())
print("\n--- last 5 setups (server time = your MT5 chart) ---")
print(setups.tail(5).to_string(index=False))
