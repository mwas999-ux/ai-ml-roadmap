"""CRT side test, step 3: keep only setups that agree with the 4H trend."""

import pandas as pd

SIDE_CANDLES = 2  # a swing needs 2 lower highs (or higher lows) on each side

h4 = pd.read_csv("data/eurusd_crt_h4.csv", parse_dates=["server_time"])
setups = pd.read_csv("data/eurusd_crt_setups.csv", parse_dates=["sweep_time"])

trend, swing_high, swing_low = "NONE", None, None
trends = []
for i in range(len(h4)):
    # the candle 2 back can only be called a swing now, after 2 more have closed
    j = i - SIDE_CANDLES
    if j >= SIDE_CANDLES:
        around = h4.iloc[j - SIDE_CANDLES : i + 1].drop(h4.index[j])
        if h4.high[j] > around.high.max():
            swing_high = h4.high[j]
        if h4.low[j] < around.low.min():
            swing_low = h4.low[j]
    # a CLOSE past the last swing sets the trend; it stays until the other side breaks
    if swing_high is not None and h4.close[i] > swing_high:
        trend = "UP"
    elif swing_low is not None and h4.close[i] < swing_low:
        trend = "DOWN"
    trends.append(trend)

# a 4H trend is only known once that candle has closed
known = pd.DataFrame(
    {"known_at": h4.server_time + pd.Timedelta(hours=4), "trend": trends}
)
setups["formed_at"] = setups.sweep_time + pd.Timedelta(hours=1)
setups = pd.merge_asof(
    setups.sort_values("formed_at"), known, left_on="formed_at", right_on="known_at"
)

wanted = setups.side.map({"BUY": "UP", "SELL": "DOWN"})
setups["kept"] = setups.trend == wanted
setups.to_csv("data/eurusd_crt_setups_trend.csv", index=False)

print(f"plain setups: {len(setups)}")
print(f"kept with 4H trend: {setups.kept.sum()} ({setups.kept.mean():.0%})")
print("\n--- by side ---")
print(setups.groupby("side").kept.agg(plain="size", kept="sum").to_string())
print("\n--- last 5 setups ---")
cols = ["sweep_time", "side", "trend", "kept"]
print(setups[cols].tail(5).to_string(index=False))
