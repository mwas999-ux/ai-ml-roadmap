"""Week 13 Day 2b: the candle rule in Backtrader, checked against pandas."""

import backtrader as bt
import numpy as np
import pandas as pd

PIP = 0.0001
SIZE = 10_000  # at this size, 1 pip = $1
COST = 1.0  # pips per round trip
CASH = 100_000

df = pd.read_csv("data/eurusd_mt5_d1.csv", index_col="Date", parse_dates=True)


class CandleRule(bt.Strategy):
    def next(self):
        # runs after a day closes; the order fills at the NEXT day's open
        colour = np.sign(self.data.close[0] - self.data.open[0])
        self.order_target_size(target=int(colour) * SIZE)


cerebro = bt.Cerebro()
cerebro.addstrategy(CandleRule)
cerebro.adddata(bt.feeds.PandasData(dataname=df, volume=None, openinterest=None))
cerebro.broker.setcash(CASH)
cerebro.broker.setcommission(
    commission=COST / 2 * PIP,  # half on each side
    commtype=bt.CommInfoBase.COMM_FIXED,
    stocklike=True,
)
cerebro.run()
bt_result = cerebro.broker.getvalue() - CASH

# The same thing by hand in pandas
position = np.sign(df["Close"] - df["Open"]).shift(1).fillna(0)
next_open = df["Open"].shift(-1).fillna(df["Close"])  # last day: value at close
gross = (position * (next_open - df["Open"]) / PIP).sum()
cost = (position.diff().abs().fillna(0) * COST / 2).sum()

print(f"Days: {len(df)}")
print(f"Backtrader result: ${bt_result:,.2f}")
print(f"Pandas result:     {gross - cost:,.2f} pips")
print(f"Before cost: {gross:,.2f} pips   cost: {cost:,.2f} pips")
