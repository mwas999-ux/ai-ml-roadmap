"""Week 10 Day 4: RSI, MACD and Bollinger Bands, calculated by hand."""

import pandas as pd

PIP = 0.0001
df = pd.read_csv("data/eurusd_daily_built.csv", index_col="Date", parse_dates=True)
close = df["Close"]

# 1. RSI (14): are recent moves mostly up or mostly down? (0 to 100)
change = close.diff()
gain = change.clip(lower=0).ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
loss = (-change.clip(upper=0)).ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
df["rsi"] = 100 - 100 / (1 + gain / loss)

# 2. MACD: is the short average pulling away from the long average?
fast = close.ewm(span=12, adjust=False).mean()
slow = close.ewm(span=26, adjust=False).mean()
df["macd"] = fast - slow
df["macd_signal"] = df["macd"].ewm(span=9, adjust=False).mean()

# 3. Bollinger Bands: where is price compared with its normal range?
middle = close.rolling(20).mean()
spread = close.rolling(20).std(ddof=0)
df["bb_upper"] = middle + 2 * spread
df["bb_lower"] = middle - 2 * spread
# 0 = on the lower band, 1 = on the upper band
df["bb_position"] = (close - df["bb_lower"]) / (df["bb_upper"] - df["bb_lower"])

# Remove the warm-up rows, before the averages have enough history
clean = df.iloc[34:].dropna()
clean.to_csv("data/eurusd_features.csv", index_label="Date")

last = clean.iloc[-1]
print("Rows before:", len(df), " after warm-up:", len(clean))
print("Newest day :", clean.index[-1].date(), f" Close {last['Close']:.5f}")
print()
print(f"RSI             : {last['rsi']:.1f}")
print(f"MACD            : {last['macd'] / PIP:+.1f} pips")
print(f"MACD signal     : {last['macd_signal'] / PIP:+.1f} pips")
print(f"Upper band      : {last['bb_upper']:.5f}")
print(f"Lower band      : {last['bb_lower']:.5f}")
print(f"Band position   : {last['bb_position']:.2f}")
