"""Week 10 project: EUR/USD data pipeline. Fetch, check, calculate, visualize."""

import os

import mplfinance as mpf
import pandas as pd
import yfinance as yf
from ta.momentum import RSIIndicator
from ta.trend import MACD
from ta.volatility import BollingerBands

PIP = 0.0001
RAW = "data/eurusd_daily_built.csv"
FEATURES = "data/eurusd_features.csv"
CHART = "week10/project/eurusd_indicators.png"


def fetch():
    """Hourly prices from Yahoo, turned into finished weekday bars."""
    hourly = yf.Ticker("EURUSD=X").history(period="700d", interval="1h")
    if hourly.empty:
        raise SystemExit("No data came back. Run again.")
    hourly.index = hourly.index.tz_convert("Europe/London")
    days = hourly.resample("1D")
    bars = days.agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"})
    bars = bars[days["Close"].count() >= 20]
    bars.index = bars.index.tz_localize(None)
    bars = bars[
        (bars.index.dayofweek < 5) & (bars.index < pd.Timestamp.now().normalize())
    ]
    bars.index.name = "Date"
    return bars


def keep_history(new):
    """Yahoo only gives recent hourly data, so keep the older days we already saved."""
    if os.path.exists(RAW):
        old = pd.read_csv(RAW, index_col="Date", parse_dates=True)
        new = pd.concat([old, new])
        new = new[~new.index.duplicated(keep="last")].sort_index()
    return new


def check(bars):
    """Stop if the data looks broken, like Yahoo's daily Close did."""
    if bars.isna().any().any():
        raise SystemExit("Check failed: empty values")
    top, bottom = bars[["Open", "Close"]].max(axis=1), bars[["Open", "Close"]].min(
        axis=1
    )
    if ((bars["High"] < top) | (bars["Low"] > bottom)).any():
        raise SystemExit("Check failed: Open or Close outside High-Low")
    share = (
        (bars["Close"] - bars["Open"]).abs() / (bars["High"] - bars["Low"])
    ).median()
    if share < 0.15:
        raise SystemExit(f"Check failed: candle bodies too small ({share:.0%})")
    print(f"Checks passed: {len(bars)} days, body/range {share:.0%}")


def add_features(bars):
    df = bars.copy()
    close = df["Close"]
    macd = MACD(close, window_slow=26, window_fast=12, window_sign=9)
    bands = BollingerBands(close, window=20, window_dev=2)
    df["move_pips"] = close.diff() / PIP
    df["rsi"] = RSIIndicator(close, window=14).rsi()
    df["macd_pips"] = macd.macd() / PIP
    df["macd_signal_pips"] = macd.macd_signal() / PIP
    df["bb_upper"] = bands.bollinger_hband()
    df["bb_lower"] = bands.bollinger_lband()
    df["bb_position"] = (close - df["bb_lower"]) / (df["bb_upper"] - df["bb_lower"])
    return df.iloc[34:].dropna()  # drop the warm-up rows


def draw(df):
    recent = df.tail(120)
    extra = [
        mpf.make_addplot(recent[["bb_upper", "bb_lower"]], color="gray", width=0.8),
        mpf.make_addplot(recent["rsi"], panel=1, ylabel="RSI", color="purple"),
        mpf.make_addplot(
            recent["macd_pips"],
            panel=2,
            color="blue",
            ylabel="MACD pips",
            secondary_y=False,
        ),
        mpf.make_addplot(
            recent["macd_signal_pips"], panel=2, color="orange", secondary_y=False
        ),
    ]
    mpf.plot(
        recent,
        type="candle",
        style="yahoo",
        addplot=extra,
        figsize=(12, 9),
        panel_ratios=(3, 1, 1),
        title="EUR/USD daily, last 120 days",
        ylabel="Price",
        savefig=dict(fname=CHART, dpi=150),
    )


os.makedirs("data", exist_ok=True)
os.makedirs("week10/project", exist_ok=True)

bars = keep_history(fetch())
check(bars)
bars.to_csv(RAW)

features = add_features(bars)
features.to_csv(FEATURES)
draw(features)

last = features.iloc[-1]
print(f"Features saved: {len(features)} rows -> {FEATURES}")
print(f"Chart saved   : {CHART}")
print(f"Newest day    : {features.index[-1].date()}  Close {last['Close']:.5f}")
print(
    f"RSI {last['rsi']:.1f} | MACD {last['macd_pips']:+.1f} pips | band position {last['bb_position']:.2f}"
)
