"""Week 13 Day 2: pull EUR/USD daily history from your MT5 broker."""

import MetaTrader5 as mt5
import pandas as pd

PIP = 0.0001
OUT = "data/eurusd_mt5_d1.csv"

if not mt5.initialize():
    raise SystemExit(f"MT5 did not connect: {mt5.last_error()}")

names = [s.name for s in (mt5.symbols_get("*EURUSD*") or [])]
if not names:
    raise SystemExit("No EURUSD symbol found. Is MT5 logged in?")
symbol = "EURUSD" if "EURUSD" in names else names[0]
mt5.symbol_select(symbol, True)

# start at 1: skip the newest bar, it may be unfinished
rates = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_D1, 1, 1500)
if rates is None or len(rates) == 0:
    raise SystemExit(f"No history: {mt5.last_error()}")
point = mt5.symbol_info(symbol).point
mt5.shutdown()

df = pd.DataFrame(rates)
df["Date"] = pd.to_datetime(df["time"], unit="s")
df = df.rename(columns={"open": "Open", "high": "High", "low": "Low", "close": "Close"})
df["spread_pips"] = df["spread"] * point / PIP
df = df[["Date", "Open", "High", "Low", "Close", "spread_pips"]].set_index("Date")
df.to_csv(OUT)

body = (df["Close"] - df["Open"]).abs()
print(f"Symbol {symbol}: {len(df)} days, {df.index[0].date()} to {df.index[-1].date()}")
print(f"Body/range: {(body / (df['High'] - df['Low'])).median():.0%}")
print(f"Smallest candle above zero: {body[body > 0].min() / PIP:.2f} pips")
print(f"Weekend bars: {(df.index.dayofweek >= 5).sum()}")
print(
    f"Spread pips: middle {df['spread_pips'].median():.1f}, "
    f"9 in 10 days at or below {df['spread_pips'].quantile(0.9):.1f}"
)

yahoo = pd.read_csv("data/eurusd_daily_built.csv", index_col="Date", parse_dates=True)
both = df.join(yahoo, rsuffix="_yahoo", how="inner")
gap = (both["Close"] - both["Close_yahoo"]).abs() / PIP
print(
    f"Close gap vs Yahoo: middle {gap.median():.1f} pips over {len(both)} shared days"
)
print(df.tail(3).to_string())
