"""CRT step 4: simulate AGGRESSIVE entries (5M and 15M), trades followed on M5."""

import pandas as pd

PIP, COST = 0.0001, 1.0  # cost in pips per trade
START = pd.Timestamp("2025-09-03")  # the dates 5M and 15M both cover


def load(name):
    return pd.read_csv(f"data/eurusd_crt_{name}.csv", parse_dates=["server_time"])


m5 = load("m5")
entry_bars = {"5M": load("m5"), "15M": load("m15")}
setups = pd.read_csv(
    "data/eurusd_crt_setups_trend.csv", parse_dates=["sweep_time", "formed_at"]
)
setups = setups[setups.formed_at >= START].sort_values("formed_at")


def follow(entry_time, entry, stop, far, sign):
    """Return (pips before cost, exit time). sign is +1 for BUY, -1 for SELL."""
    midnight = entry_time.normalize() + pd.Timedelta(days=1)
    first, last = m5.server_time.searchsorted([entry_time, midnight])
    risk = (entry - stop) * sign
    one_to_one = entry + sign * risk
    half, pips, bar = False, 0.0, None
    for bar in m5.iloc[first:last].itertuples():
        worst = bar.low if sign == 1 else bar.high
        best = bar.high if sign == 1 else bar.low
        done = bar.server_time + pd.Timedelta(minutes=5)
        if (worst - stop) * sign <= 0:  # stop first if both in one candle
            left = 0.5 if half else 1.0
            return pips - left * risk / PIP, done
        if not half and (best - one_to_one) * sign >= 0:
            half, pips = True, 0.5 * risk / PIP
        if half and (best - far) * sign >= 0:
            return pips + 0.5 * (far - entry) * sign / PIP, done
    left = 0.5 if half else 1.0  # time exit: close what is still open
    return pips + left * (bar.close - entry) * sign / PIP, midnight


def run(bars, rows):
    trades, skipped = [], {"no_data": 0, "below_1to1": 0, "trade_open": 0}
    open_until = START
    for s in rows.itertuples():
        i = bars.server_time.searchsorted(s.formed_at)
        if i >= len(bars) or bars.server_time.iloc[i] - s.formed_at >= pd.Timedelta(
            hours=1
        ):
            skipped["no_data"] += 1
            continue
        entry_time, entry = bars.server_time.iloc[i], bars.open.iloc[i]
        sign = 1 if s.side == "BUY" else -1
        stop = s.sweep_extreme - sign * PIP
        far = s.range_high if sign == 1 else s.range_low
        risk = round((entry - stop) * sign / PIP, 1)
        reward = round((far - entry) * sign / PIP, 1)
        if risk <= 0 or reward < risk:
            skipped["below_1to1"] += 1
            continue
        if entry_time < open_until:
            skipped["trade_open"] += 1
            continue
        pips, open_until = follow(entry_time, entry, stop, far, sign)
        trades.append(
            {
                "entry_time": entry_time,
                "side": s.side,
                "entry": entry,
                "stop": round(stop, 5),
                "range_end": far,
                "risk_pips": risk,
                "pips": round(pips - COST, 1),
                "exit_time": open_until,
            }
        )
    return pd.DataFrame(trades), skipped


results, saved = [], []
for tf, bars in entry_bars.items():
    for layer, rows in (("plain", setups), ("4H trend", setups[setups.kept])):
        t, skipped = run(bars, rows)
        if t.empty:
            print(tf, layer, "no trades", skipped)
            continue
        equity = t.pips.cumsum()
        results.append(
            {
                "entry": tf,
                "layer": layer,
                "setups": len(rows),
                "trades": len(t),
                "win%": round((t.pips > 0).mean() * 100, 1),
                "pips": round(t.pips.sum(), 1),
                "avg_R": round((t.pips / t.risk_pips).mean(), 2),
                "max_dd": round((equity - equity.cummax().clip(lower=0)).min(), 1),
                **skipped,
            }
        )
        saved.append(t.assign(entry_tf=tf, layer=layer))

pd.concat(saved).to_csv("data/eurusd_crt_trades.csv", index=False)
print(f"from {START.date()}, cost {COST} pip per trade")
print(pd.DataFrame(results).to_string(index=False))
print("\n--- last 3 trades, 5M with 4H trend (check one on your chart) ---")
for t in saved:
    if t.entry_tf.iloc[0] == "5M" and t.layer.iloc[0] == "4H trend":
        print(t.drop(columns=["entry_tf", "layer"]).tail(3).to_string(index=False))
