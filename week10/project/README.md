# Week 10: EUR/USD data pipeline

Part of an AI trading bot built for learning. Demo and research only, not trading advice.

## Run

    pip install yfinance pandas ta mplfinance
    python week10/project/pipeline.py

Run from the project root.

## What it does

1. Fetches hourly EUR/USD from Yahoo Finance and builds daily bars (London days).
2. Merges them with bars saved earlier, then checks them for broken values.
3. Calculates daily move, RSI (14), MACD (12, 26, 9) and Bollinger Bands (20, 2).
4. Saves `data/eurusd_features.csv` (not committed) and `eurusd_indicators.png`.

## What I found

- Yahoo's daily EUR/USD bars had a faulty Close: it was almost the same as the Open.
  Bars built from hourly data agreed reasonably with Alpha Vantage over 100 days.
- Price is not stationary. Daily moves are steadier, though their spread still changes.
- Price closely follows the day before (0.993 on the faulty daily file), so a good-looking
  price prediction can be worthless.

## Limits

- Yahoo data is not my broker's data. MT5 history comes before backtesting.
- A day is counted only if it has at least 20 hourly prices.
- `pandas-ta` does not install on Python 3.14, so the `ta` library is used.
- No model and no trading signal yet.