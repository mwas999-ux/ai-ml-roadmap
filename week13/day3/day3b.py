"""Week 13 Day 3b: supply and demand trades, target before stop, on MT5 data."""

import pandas as pd

PIP = 0.0001
COST = 1.0  # pips per trade
BUFFER, REWARD, LIMIT = 2, 2, 10  # agreed before seeing results: do not tune
STRONG, INDECISION, SIDE = 1.5, 0.5, 2  # same as Week 11

df = pd.read_csv("data/eurusd_mt5_d1.csv", index_col="Date", parse_dates=True)
body = (df["Close"] - df["Open"]).abs()
size = df["High"] - df["Low"]
usual = body.rolling(20).mean().shift(1)

# 1. Zones: indecision candle, strong move, gap
zones = []
for i in range(2, len(df)):
    one, two, three = df.iloc[i - 2], df.iloc[i - 1], df.iloc[i]
    if not body.iloc[i - 1] >= STRONG * usual.iloc[i - 1]:
        continue
    if not body.iloc[i - 2] <= INDECISION * size.iloc[i - 2]:
        continue
    if two["Close"] > two["Open"] and three["Low"] > one["High"]:
        kind = "demand"
    elif two["Close"] < two["Open"] and three["High"] < one["Low"]:
        kind = "supply"
    else:
        continue
    zones.append({"type": kind, "known": i, "low": one["Low"], "high": one["High"]})

# 2. First return of each zone; drop doubles
kept = []
for z in zones:
    later = df.iloc[z["known"] + 1 :]
    hit = (
        later["Low"] <= z["high"]
        if z["type"] == "demand"
        else later["High"] >= z["low"]
    )
    z["tap"] = df.index.get_loc(hit.idxmax()) if hit.any() else None
    double = any(
        old["type"] == z["type"]
        and old["low"] <= z["high"]
        and z["low"] <= old["high"]
        and (old["tap"] is None or old["tap"] > z["known"])
        for old in kept
    )
    if not double:
        kept.append(z)

# 3. Trend by break of structure
trend, state, swing_high, swing_low = [], "none", None, None
for i in range(len(df)):
    j = i - SIDE
    if j >= SIDE:
        around = df.iloc[j - SIDE : j + SIDE + 1]
        others = around.drop(around.index[SIDE])
        if df["High"].iloc[j] > others["High"].max():
            swing_high = df["High"].iloc[j]
        if df["Low"].iloc[j] < others["Low"].min():
            swing_low = df["Low"].iloc[j]
    close = df["Close"].iloc[i]
    if swing_high is not None and close > swing_high:
        state = "up"
    elif swing_low is not None and close < swing_low:
        state = "down"
    trend.append(state)


# 4. Play out each with-trend trade
def play(z):
    side = 1 if z["type"] == "demand" else -1
    edge = z["high"] if side == 1 else z["low"]
    stop = (z["low"] if side == 1 else z["high"]) - side * BUFFER * PIP
    start = z["tap"]
    first_open = df["Open"].iloc[start]
    at_open = side * (first_open - edge) <= 0  # opened already at or past the edge
    entry = first_open if at_open else edge
    risk = side * (edge - stop)
    target = entry + side * REWARD * risk

    for n in range(LIMIT):
        i = start + n
        if i >= len(df):
            return None  # still open when the data ends
        o, h, l, c = df[["Open", "High", "Low", "Close"]].iloc[i]
        worst, best = (l, h) if side == 1 else (h, l)
        later_day = n > 0
        if later_day and side * (o - stop) <= 0:
            exit_price, why = o, "stop"  # gapped past the stop
        elif later_day and side * (o - target) >= 0:
            exit_price, why = o, "target"  # gapped past the target
        elif side * (worst - stop) <= 0:
            exit_price, why = stop, "stop"  # stop is checked first
            if not later_day and side * (entry - stop) <= 0:
                exit_price = entry  # opened beyond the stop
        elif side * (c - target) >= 0 or (
            (later_day or at_open) and side * (best - target) >= 0
        ):
            exit_price, why = target, "target"
        elif n == LIMIT - 1:
            exit_price, why = c, "time"
        else:
            continue
        pips = side * (exit_price - entry) / PIP - COST
        return {
            "type": z["type"],
            "entry_date": df.index[start].date(),
            "exit_date": df.index[i].date(),
            "entry": round(entry, 5),
            "stop": round(stop, 5),
            "target": round(target, 5),
            "why": why,
            "pips": round(pips, 1),
            "R": round(pips / (risk / PIP), 2),
        }


trades = []
for z in kept:
    if z["tap"] is None:
        continue
    wanted = "up" if z["type"] == "demand" else "down"
    if trend[z["tap"] - 1] != wanted:  # trend as known the day before
        continue
    trade = play(z)
    if trade:
        trades.append(trade)

t = pd.DataFrame(trades).sort_values("entry_date")
t.to_csv("data/eurusd_week13_trades.csv", index=False)

wins = int((t["pips"] > 0).sum())
print(f"Days: {len(df)}   zones kept: {len(kept)}   closed trades: {len(t)}")
print(f"Exits: {t['why'].value_counts().to_dict()}")
print(f"Won: {wins} of {len(t)} ({wins / len(t):.1%})   break-even is about 33%+")
print(
    f"Total: {t['pips'].sum():+.0f} pips   {t['R'].sum():+.1f} R   "
    f"average {t['R'].mean():+.2f} R per trade"
)
print("\nLast 3 trades")
print(t.tail(3).to_string(index=False))
