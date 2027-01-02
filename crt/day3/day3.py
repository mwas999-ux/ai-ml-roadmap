"""CRT step 6: 4H trend + 4H supply/demand zone (Week 11 rules), both entry types."""

import contextlib
import io
import runpy

import pandas as pd

STRONG, INDECISION = 1.5, 0.5  # same numbers as week11/day3/day3.py


def load(name):
    return pd.read_csv(f"data/eurusd_crt_{name}.csv", parse_dates=["server_time"])


h4, h1 = load("h4"), load("h1")
body = (h4.close - h4.open).abs()
size = h4.high - h4.low
usual = body.rolling(20).mean().shift(1)  # 20 candles BEFORE the strong one

# 1. find zones (indecision candle only, as week11/day3/day3b.py does)
zones = []
for i in range(2, len(h4)):
    one, two, three = h4.iloc[i - 2], h4.iloc[i - 1], h4.iloc[i]
    if not body[i - 1] >= STRONG * usual[i - 1]:
        continue
    if two.close > two.open and three.low > one.high:
        kind = "demand"
    elif two.close < two.open and three.high < one.low:
        kind = "supply"
    else:
        continue
    known_at = three.server_time + pd.Timedelta(hours=4)
    if body[i - 2] <= INDECISION * size[i - 2] and known_at >= h1.server_time.iloc[0]:
        zones.append(
            {
                "type": kind,
                "low": one.low,
                "high": one.high,
                "zone_time": one.server_time,
                "known_at": known_at,
            }
        )

# 2. first return (on 1H) and removal of doubles
kept = []
for z in zones:
    later = h1[h1.server_time >= z["known_at"]]
    hit = (
        later[later.low <= z["high"]]
        if z["type"] == "demand"
        else later[later.high >= z["low"]]
    )
    z["tap"] = hit.server_time.iloc[0] if len(hit) else pd.NaT
    double = any(
        o["type"] == z["type"]
        and o["low"] <= z["high"]
        and z["low"] <= o["high"]
        and (pd.isna(o["tap"]) or o["tap"] >= z["known_at"])
        for o in kept
    )
    if not double:
        kept.append(z)

# 3. a setup qualifies if its sweep candle IS the first return to a zone
taps = {(z["type"], z["tap"]) for z in kept}
setups = pd.read_csv(
    "data/eurusd_crt_setups_trend.csv", parse_dates=["sweep_time", "formed_at"]
)
setups["zone"] = [
    ("demand" if s.side == "BUY" else "supply", s.sweep_time) in taps
    for s in setups.itertuples()
]
setups.to_csv("data/eurusd_crt_setups_zone.csv", index=False)
pd.DataFrame(kept).to_csv("data/eurusd_crt_zones.csv", index=False)

# 4. reuse the tested simulators from day2 (their own printout is hidden)
with contextlib.redirect_stdout(io.StringIO()):
    aggressive = runpy.run_path("crt/day2/day2.py")
    conservative = runpy.run_path("crt/day2/day2b.py")

rows = setups[(setups.formed_at >= aggressive["START"]) & setups.kept & setups.zone]
print(f"4H zones: {len(zones)} found, {len(kept)} after removing doubles")
print(
    f"setups with trend + zone: {(setups.kept & setups.zone).sum()} in all, "
    f"{len(rows)} from {aggressive['START'].date()}"
)

results = []
runs = [
    (
        "aggressive 5M/15M",
        lambda: aggressive["run"](aggressive["entry_bars"]["5M"], rows),
    )
]
for tf, (bars, step) in conservative["frames"].items():
    candles = bars.set_index("server_time")
    runs.append(
        (f"FVG {tf}", lambda c=candles, st=step: conservative["run"](c, st, rows))
    )
for name, go in runs:
    t, _ = go()
    if t.empty:
        results.append({"entry": name, "trades": 0})
        continue
    results.append(
        {
            "entry": name,
            "trades": len(t),
            "win%": round((t.pips > 0).mean() * 100, 1),
            "pips": round(t.pips.sum(), 1),
            "before_cost": round(t.pips.sum() + len(t), 1),
            "avg_R": round((t.pips / t.risk_pips).mean(), 2),
        }
    )
    if name.startswith("aggressive"):
        t.to_csv("data/eurusd_crt_trades_zone.csv", index=False)
print(pd.DataFrame(results).to_string(index=False))
print("\n--- last 3 qualifying setups (check one on your 4H chart) ---")
print(rows[["sweep_time", "side", "sweep_extreme"]].tail(3).to_string(index=False))
