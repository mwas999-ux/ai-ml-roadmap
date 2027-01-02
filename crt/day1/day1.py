"""CRT side test, step 1: pull EUR/USD bars from MT5 and check the broker clock."""

from pathlib import Path

import MetaTrader5 as mt5
import pandas as pd

SYMBOL = "EURUSD"
DATA = Path("data")
# name: (MT5 timeframe, number of bars to ask for)
FRAMES = {
    "h4": (mt5.TIMEFRAME_H4, 6000),
    "h1": (mt5.TIMEFRAME_H1, 20000),
    "m15": (mt5.TIMEFRAME_M15, 70000),
    "m5": (mt5.TIMEFRAME_M5, 99000),
}

if not mt5.initialize():
    raise SystemExit(
        f"MT5 did not start: {mt5.last_error()} (open MT5 and log in first)"
    )

DATA.mkdir(exist_ok=True)
bars = {}
try:
    if not mt5.symbol_select(SYMBOL, True):
        raise SystemExit(f"Symbol {SYMBOL} not found: {mt5.last_error()}")

    print("--- bars pulled ---")
    for name, (timeframe, count) in FRAMES.items():
        # start at 1 to skip the newest bar, which may still be forming
        rates = mt5.copy_rates_from_pos(SYMBOL, timeframe, 1, count)
        if rates is None or len(rates) == 0:
            print(f"{name}: nothing returned, error {mt5.last_error()}")
            continue
        df = pd.DataFrame(rates)
        # MT5 times are the broker's clock, not UTC and not Nairobi time
        df.insert(0, "server_time", pd.to_datetime(df.pop("time"), unit="s"))
        df.to_csv(DATA / f"eurusd_crt_{name}.csv", index=False)
        bars[name] = df
        print(
            f"{name:>3}: {len(df):6d} bars  {df.server_time.iloc[0]}  to  {df.server_time.iloc[-1]}"
        )
finally:
    mt5.shutdown()

if "h1" in bars:
    times = bars["h1"].server_time
    gap = times.diff() > pd.Timedelta(hours=36)  # a weekend (or long holiday)
    opens = times[gap]
    closes = times.shift(1)[gap]

    print("\n--- first H1 bar after each weekend (server time) ---")
    print(opens.dt.strftime("%a %H:%M").value_counts().head(4).to_string())
    print("\n--- last H1 bar before each weekend (server time) ---")
    print(closes.dt.strftime("%a %H:%M").value_counts().head(4).to_string())
