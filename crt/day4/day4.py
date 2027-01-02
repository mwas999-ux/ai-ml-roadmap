"""CRT step 7: SECOND TRY - 15M range and sweep, 5M entries, same rules as the 1H test."""

import contextlib
import io
import runpy

import pandas as pd


def load(name):
    return pd.read_csv(f"data/eurusd_crt_{name}.csv", parse_dates=["server_time"])


h4, m15 = load("h4"), load("m15")
START = pd.Timestamp("2025-09-03")

# 1. 15M setups: sweep one side only, close back inside, close between 09:00 and 17:00
prev = m15.shift(1)
closes = m15.server_time + pd.Timedelta(minutes=15)
minute = closes.dt.hour * 60 + closes.dt.minute
took_low, took_high = m15.low < prev.low, m15.high > prev.high
ok = (
    (m15.server_time - prev.server_time == pd.Timedelta(minutes=15))
    & minute.between(9 * 60, 17 * 60)
    & (m15.close > prev.low)
    & (m15.close < prev.high)
    & (took_low != took_high)
)
buy = took_low[ok]
setups = pd.DataFrame(
    {
        "sweep_time": m15.server_time[ok],
        "formed_at": closes[ok],
        "side": buy.map({True: "BUY", False: "SELL"}),
        "range_high": prev.high[ok],
        "range_low": prev.low[ok],
        "sweep_extreme": m15.low[ok].where(buy, m15.high[ok]),
    }
)

# 2. 4H trend (same as day1c.py)
trend, swing_high, swing_low, trends = "NONE", None, None, []
for i in range(len(h4)):
    j = i - 2
    if j >= 2:
        around = h4.iloc[j - 2 : i + 1].drop(h4.index[j])
        if h4.high[j] > around.high.max():
            swing_high = h4.high[j]
        if h4.low[j] < around.low.min():
            swing_low = h4.low[j]
    if swing_high is not None and h4.close[i] > swing_high:
        trend = "UP"
    elif swing_low is not None and h4.close[i] < swing_low:
        trend = "DOWN"
    trends.append(trend)
known = pd.DataFrame(
    {"known_at": h4.server_time + pd.Timedelta(hours=4), "trend": trends}
)
setups = pd.merge_asof(
    setups.sort_values("formed_at"), known, left_on="formed_at", right_on="known_at"
)
setups["kept"] = setups.trend == setups.side.map({"BUY": "UP", "SELL": "DOWN"})

# 3. 4H zones (same as day3.py, but the first return is found on 15M)
body, size = (h4.close - h4.open).abs(), h4.high - h4.low
usual = body.rolling(20).mean().shift(1)
zones = []
for i in range(2, len(h4)):
    one, two, three = h4.iloc[i - 2], h4.iloc[i - 1], h4.iloc[i]
    if not body[i - 1] >= 1.5 * usual[i - 1]:
        continue
    if two.close > two.open and three.low > one.high:
        kind = "demand"
    elif two.close < two.open and three.high < one.low:
        kind = "supply"
    else:
        continue
    known_at = three.server_time + pd.Timedelta(hours=4)
    if body[i - 2] > 0.5 * size[i - 2] or known_at < m15.server_time.iloc[0]:
        continue
    later = m15[m15.server_time >= known_at]
    hit = (
        later[later.low <= one.high]
        if kind == "demand"
        else later[later.high >= one.low]
    )
    tap = hit.server_time.iloc[0] if len(hit) else pd.NaT
    if not any(
        o["type"] == kind
        and o["low"] <= one.high
        and one.low <= o["high"]
        and (pd.isna(o["tap"]) or o["tap"] >= known_at)
        for o in zones
    ):
        zones.append({"type": kind, "low": one.low, "high": one.high, "tap": tap})
taps = {(z["type"], z["tap"]) for z in zones}
setups["zone"] = [
    ("demand" if s.side == "BUY" else "supply", s.sweep_time) in taps
    for s in setups.itertuples()
]
setups = setups[setups.formed_at >= START]
setups.to_csv("data/eurusd_crt_setups_15m.csv", index=False)

# 4. reuse the tested simulators from day2
with contextlib.redirect_stdout(io.StringIO()):
    aggressive = runpy.run_path("crt/day2/day2.py")
    conservative = runpy.run_path("crt/day2/day2b.py")
bars, step = conservative["frames"]["5M"]
candles = bars.set_index("server_time")

results, saved = [], []
for layer, rows in (
    ("plain", setups),
    ("4H trend", setups[setups.kept]),
    ("trend+zone", setups[setups.kept & setups.zone]),
):
    for entry, go in (
        ("aggressive", lambda: aggressive["run"](bars, rows)),
        ("FVG", lambda: conservative["run"](candles, step, rows)),
    ):
        t, _ = go()
        row = {"layer": layer, "entry": entry, "setups": len(rows), "trades": len(t)}
        if len(t):
            row.update(
                {
                    "win%": round((t.pips > 0).mean() * 100, 1),
                    "pips": round(t.pips.sum(), 1),
                    "before_cost": round(t.pips.sum() + len(t), 1),
                    "avg_R": round((t.pips / t.risk_pips).mean(), 2),
                    "avg_risk": round(t.risk_pips.mean(), 1),
                }
            )
            saved.append(t.assign(layer=layer, entry_type=entry))
        results.append(row)

if saved:
    pd.concat(saved).to_csv("data/eurusd_crt_trades_15m.csv", index=False)
print(f"SECOND TRY: 15M range, 5M entry, from {START.date()}, 1 pip cost")
print(pd.DataFrame(results).to_string(index=False))
