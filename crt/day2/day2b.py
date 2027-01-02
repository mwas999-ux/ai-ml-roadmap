"""CRT step 5: CONSERVATIVE entries (first FVG within 3h, on 5M and 15M), followed on M5."""

import pandas as pd

PIP, COST = 0.0001, 1.0
START = pd.Timestamp("2025-09-03")
FIVE = pd.Timedelta(minutes=5)


def load(name):
    return pd.read_csv(f"data/eurusd_crt_{name}.csv", parse_dates=["server_time"])


m5 = load("m5")
frames = {"5M": (load("m5"), FIVE), "15M": (load("m15"), pd.Timedelta(minutes=15))}
setups = pd.read_csv(
    "data/eurusd_crt_setups_trend.csv", parse_dates=["sweep_time", "formed_at"]
)
setups = setups[setups.formed_at >= START].sort_values("formed_at")


def find_entry(s, candles, step):
    """Return ('filled', trade details) or (reason there is no trade, None)."""
    sign = 1 if s.side == "BUY" else -1
    stop = s.sweep_extreme - sign * PIP
    far = s.range_high if sign == 1 else s.range_low
    first, last = m5.server_time.searchsorted(
        [s.formed_at, s.formed_at + pd.Timedelta(hours=3)]
    )
    if first == last:
        return "no_data", None
    limit = None
    for bar in m5.iloc[first:last].itertuples():
        worst = bar.low if sign == 1 else bar.high
        best = bar.high if sign == 1 else bar.low
        stop_hit = (worst - stop) * sign <= 0
        target_hit = (best - far) * sign >= 0
        if limit is not None and (worst - limit) * sign <= 0:  # price came back
            if (bar.open - stop) * sign <= 0:
                return "cancelled", None  # opened past the stop
            if target_hit and not stop_hit and (bar.open - limit) * sign > 0:
                return "cancelled", None  # order unknown: no trade
            entry = min(bar.open, limit) if sign == 1 else max(bar.open, limit)
            return "filled", {
                "entry_time": bar.server_time,
                "sign": sign,
                "entry": entry,
                "stop": stop,
                "far": far,
                "stopped_at_once": stop_hit,
            }
        if stop_hit or target_hit:
            return "cancelled", None
        end = bar.server_time + FIVE
        if limit is None and end.minute % (step.seconds // 60) == 0:
            a, c = end - 3 * step, end - step  # 1st and 3rd candle
            if a >= s.formed_at and all(t in candles.index for t in (a, a + step, c)):
                one, three = candles.loc[a], candles.loc[c]
                gap = three.low > one.high if sign == 1 else three.high < one.low
                if gap:
                    limit = three.low if sign == 1 else three.high
                    risk = round((limit - stop) * sign / PIP, 1)
                    if round((far - limit) * sign / PIP, 1) < risk:
                        return "below_1to1", None
    return ("no_fvg" if limit is None else "not_filled"), None


def follow(entry_time, entry, stop, far, sign):
    """Same management as day2.py. Returns (pips before cost, exit time)."""
    midnight = entry_time.normalize() + pd.Timedelta(days=1)
    first, last = m5.server_time.searchsorted([entry_time + FIVE, midnight])
    risk = (entry - stop) * sign
    one_to_one = entry + sign * risk
    half, pips, close = False, 0.0, m5.close.iloc[first - 1]
    for bar in m5.iloc[first:last].itertuples():
        worst = bar.low if sign == 1 else bar.high
        best = bar.high if sign == 1 else bar.low
        close = bar.close
        if (worst - stop) * sign <= 0:
            return pips - (0.5 if half else 1.0) * risk / PIP, bar.server_time + FIVE
        if not half and (best - one_to_one) * sign >= 0:
            half, pips = True, 0.5 * risk / PIP
        if half and (best - far) * sign >= 0:
            return pips + 0.5 * (far - entry) * sign / PIP, bar.server_time + FIVE
    return pips + (0.5 if half else 1.0) * (close - entry) * sign / PIP, midnight


def run(candles, step, rows):
    skipped = dict.fromkeys(
        ["no_data", "no_fvg", "not_filled", "cancelled", "below_1to1", "trade_open"], 0
    )
    filled = []
    for s in rows.itertuples():
        status, trade = find_entry(s, candles, step)
        if status == "filled":
            filled.append(trade)
        else:
            skipped[status] += 1
    trades, open_until = [], START
    for f in sorted(filled, key=lambda f: f["entry_time"]):  # one trade at a time
        if f["entry_time"] < open_until:
            skipped["trade_open"] += 1
            continue
        entry, stop, sign = f["entry"], f["stop"], f["sign"]
        risk = (entry - stop) * sign / PIP
        if f["stopped_at_once"]:
            pips, open_until = -risk, f["entry_time"] + FIVE
        else:
            pips, open_until = follow(f["entry_time"], entry, stop, f["far"], sign)
        trades.append(
            {
                "entry_time": f["entry_time"],
                "side": "BUY" if sign == 1 else "SELL",
                "entry": round(entry, 5),
                "stop": round(stop, 5),
                "range_end": f["far"],
                "risk_pips": round(risk, 1),
                "pips": round(pips - COST, 1),
                "exit_time": open_until,
            }
        )
    return pd.DataFrame(trades), skipped


results, saved = [], []
for tf, (bars, step) in frames.items():
    candles = bars.set_index("server_time")
    for layer, rows in (("plain", setups), ("4H trend", setups[setups.kept])):
        t, skipped = run(candles, step, rows)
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
                "before_cost": round(t.pips.sum() + COST * len(t), 1),
                "avg_R": round((t.pips / t.risk_pips).mean(), 2),
                "avg_risk": round(t.risk_pips.mean(), 1),
                "max_dd": round((equity - equity.cummax().clip(lower=0)).min(), 1),
                **skipped,
            }
        )
        saved.append(t.assign(entry_tf=tf, layer=layer))

pd.concat(saved).to_csv("data/eurusd_crt_trades_fvg.csv", index=False)
print(f"CONSERVATIVE (FVG) from {START.date()}, cost {COST} pip per trade")
print(pd.DataFrame(results).set_index(["entry", "layer"]).T.to_string())
print("\n--- last 3 trades, 5M with 4H trend ---")
for t in saved:
    if t.entry_tf.iloc[0] == "5M" and t.layer.iloc[0] == "4H trend":
        print(t.drop(columns=["entry_tf", "layer"]).tail(3).to_string(index=False))
