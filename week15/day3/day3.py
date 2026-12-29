import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

COST = 1.0  # pips per round trip

signals = pd.read_csv("data/eurusd_week15_signals.csv")
prices = pd.read_csv("data/eurusd_mt5_d1.csv").set_index("Date")
day = prices.loc[signals["trade_date"]]
opens = day["Open"].to_numpy()
closes = day["Close"].to_numpy()

signals["always_down"] = -1
rules = {
    "BOT: agree+veto": "main",
    "majority": "compare",
    "LSTM alone": "lstm",
    "XGBoost alone": "xgb",
    "always DOWN": "always_down",
}


def daily_pips(position, o, c):
    exit_price = np.append(o[1:], c[-1])  # hold to next open
    changed = np.abs(np.diff(position, prepend=0))  # pay only on changes
    return position * (exit_price - o) * 10000 - COST / 2 * changed


def report(mask, title):
    o, c = opens[mask], closes[mask]
    print(f"\n{title}: {mask.sum()} days")
    print(f"{'rule':17}{'trades':>7}{'win%':>7}{'pips':>8}{'max DD':>8}{'Sharpe':>8}")
    for name, column in rules.items():
        position = signals[column].to_numpy()[mask]
        pips = daily_pips(position, o, c)
        gross = position * (np.append(o[1:], c[-1]) - o) * 10000
        run = np.cumsum(np.diff(position, prepend=0) != 0)
        trades = (
            pd.Series(gross[position != 0]).groupby(run[position != 0]).sum() - COST
        )
        curve = np.concatenate([[0], np.cumsum(pips)])
        drawdown = (curve - np.maximum.accumulate(curve)).min()
        sharpe = pips.mean() / pips.std() * np.sqrt(252)
        print(
            f"{name:17}{len(trades):7}{(trades > 0).mean() * 100:7.1f}"
            f"{pips.sum():8.0f}{drawdown:8.0f}{sharpe:8.2f}"
        )


everything = np.ones(len(signals), dtype=bool)
report(everything, "All days")
report(signals["has_headlines"].to_numpy(), "Headline days")

# Check against Week 13, which stopped one day earlier
check = daily_pips(signals["xgb"].to_numpy()[:-1], opens[:-1], closes[:-1]).sum()
print(f"\nCheck, XGBoost on Week 13 days: {check:.0f}  (Week 13 said -254)")

# Luck test: slide the bot's signals to the wrong dates
bot = signals["main"].to_numpy()
real = daily_pips(bot, opens, closes).sum()
as_good = sum(
    daily_pips(np.roll(bot, k), opens, closes).sum() >= real for k in range(1, len(bot))
)
print(f"Slid bots doing as well as ours: {as_good} of {len(bot) - 1}")

dates = pd.to_datetime(signals["trade_date"])
plt.figure(figsize=(10, 4.5))
plt.plot(
    dates,
    np.cumsum(daily_pips(bot, opens, closes)),
    color="#1f4e79",
    linewidth=2,
    label="Bot (agree+veto)",
)
plt.plot(
    dates,
    np.cumsum(daily_pips(signals["always_down"].to_numpy(), opens, closes)),
    color="#aaaaaa",
    linewidth=1,
    label="Always DOWN",
)
plt.axhline(0, color="black", linewidth=0.6)
plt.title("EUR/USD: total pips, held trades, 1 pip per round trip")
plt.ylabel("pips")
plt.legend(frameon=False)
plt.gca().spines[["top", "right"]].set_visible(False)
plt.tight_layout()
plt.savefig("week15/day3/equity.png", dpi=130)
print("Saved week15/day3/equity.png")
