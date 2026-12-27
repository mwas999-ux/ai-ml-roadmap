"""Week 13 Day 3: the XGBoost price signal, backtested in Backtrader on MT5 data."""

import backtrader as bt
import pandas as pd
from ta.momentum import RSIIndicator
from ta.trend import MACD
from ta.volatility import BollingerBands
from xgboost import XGBClassifier

PIP = 0.0001
SIZE = 10_000  # 1 pip = $1
COST = 1.0  # pips per round trip
CASH = 100_000
FIRST_TRAIN, BLOCKS, SURE = 250, 5, 0.55  # same as Week 11, not tuned

# 1. Same price features as Weeks 10 and 11, now from broker data
df = pd.read_csv("data/eurusd_mt5_d1.csv", index_col="Date", parse_dates=True)
close = df["Close"]
macd = MACD(close, window_slow=26, window_fast=12, window_sign=9)
bands = BollingerBands(close, window=20, window_dev=2)
df["move_pips"] = close.diff() / PIP
df["rsi"] = RSIIndicator(close, window=14).rsi()
df["macd_pips"] = macd.macd() / PIP
df["macd_signal_pips"] = macd.macd_signal() / PIP
low, high = bands.bollinger_lband(), bands.bollinger_hband()
df["bb_position"] = (close - low) / (high - low)
df["lag_1"] = df["move_pips"].shift(1)
df["lag_2"] = df["move_pips"].shift(2)
df["avg_5"] = df["move_pips"].rolling(5).mean()
df["vol_5"] = df["move_pips"].rolling(5).std()
features = [
    "move_pips",
    "rsi",
    "macd_pips",
    "macd_signal_pips",
    "bb_position",
    "lag_1",
    "lag_2",
    "avg_5",
    "vol_5",
]

next_move = df["move_pips"].shift(-1)
df["target"] = (next_move > 0).astype(int)
data = df[next_move.notna()].iloc[34:].dropna()  # drop warm-up and last day

# 2. Walk-forward: always train on the past only
size = (len(data) - FIRST_TRAIN) // BLOCKS
parts = []
for k in range(BLOCKS):
    start = FIRST_TRAIN + k * size
    end = len(data) if k == BLOCKS - 1 else start + size
    train, test = data.iloc[:start], data.iloc[start:end]
    model = XGBClassifier(
        n_estimators=100, max_depth=3, learning_rate=0.05, random_state=42
    )
    model.fit(train[features], train["target"])
    part = test[["Open", "High", "Low", "Close", "target"]].copy()
    part["prob_up"] = model.predict_proba(test[features])[:, 1]
    part["lazy"] = 1 if train["target"].mean() >= 0.5 else -1
    parts.append(part)
out = pd.concat(parts)

# 3. Turn predictions into positions: 1 buy, -1 sell, 0 out
out["model"] = (out["prob_up"] > 0.5).astype(int) * 2 - 1
out["sure"] = 0
out.loc[out["prob_up"] >= SURE, "sure"] = 1
out.loc[out["prob_up"] <= 1 - SURE, "sure"] = -1


class FollowSignal(bt.Strategy):
    params = (("signal", None),)

    def next(self):
        # decided after today's close, filled at the next open
        want = self.p.signal[pd.Timestamp(self.data.datetime.date(0))]
        self.order_target_size(target=int(want) * SIZE)


def backtest(signal, cost):
    cerebro = bt.Cerebro()
    cerebro.addstrategy(FollowSignal, signal=signal.to_dict())
    cerebro.adddata(
        bt.feeds.PandasData(
            dataname=out[["Open", "High", "Low", "Close"]],
            volume=None,
            openinterest=None,
        )
    )
    cerebro.broker.setcash(CASH)
    cerebro.broker.setcommission(
        commission=cost / 2 * PIP, commtype=bt.CommInfoBase.COMM_FIXED, stocklike=True
    )
    cerebro.run()
    return cerebro.broker.getvalue() - CASH


right = int(((out["prob_up"] > 0.5).astype(int) == out["target"]).sum())
print(f"Test days: {len(out)}   {out.index[0].date()} to {out.index[-1].date()}")
print(f"Model direction right: {right} of {len(out)} ({right / len(out):.1%})\n")

rows = []
for column, name in [
    ("model", "Model, every day"),
    ("sure", "Model, only when sure"),
    ("lazy", "Lazy baseline"),
]:
    before = backtest(out[column], 0)
    after = backtest(out[column], COST)
    rows.append(
        {
            "rule": name,
            "days_in_market": int((out[column] != 0).sum()),
            "before_cost": round(before),
            "cost": round(before - after),
            "after_cost": round(after),
        }
    )
print(pd.DataFrame(rows).to_string(index=False))

out.to_csv("data/eurusd_week13_signals.csv")
print("\nSaved -> data/eurusd_week13_signals.csv")
