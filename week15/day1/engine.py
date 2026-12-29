import pandas as pd

prices = pd.read_csv("data/eurusd_mt5_d1.csv")
xgb = pd.read_csv("data/eurusd_week13_signals.csv")
lstm = pd.read_csv("data/eurusd_week15_lstm.csv")
news = pd.read_csv("data/sentiment_by_day.csv")

assert list(xgb["Date"]) == list(lstm["Date"]), "LSTM and XGBoost dates differ"

dates = list(prices["Date"])
next_day = dict(zip(dates[:-1], dates[1:]))

votes = pd.DataFrame(
    {
        "decide_date": xgb["Date"],
        "trade_date": xgb["Date"].map(next_day),
        "lstm": lstm["lstm"],
        "xgb": xgb["model"],
    }
)
votes = votes.merge(
    news[["Date", "price", "news"]], left_on="trade_date", right_on="Date", how="left"
)

overlap = votes.dropna(subset=["price"])
same = (overlap["xgb"] == overlap["price"]).sum()
print(f"Date check: {same} of {len(overlap)} days match")

votes["has_headlines"] = votes["Date"].notna()
votes["news"] = votes["news"].fillna(0).astype(int)
votes = votes[["decide_date", "trade_date", "lstm", "xgb", "news", "has_headlines"]]
votes.to_csv("data/eurusd_week15_votes.csv", index=False)

recent = votes[votes["has_headlines"]]
print("\nDays with headlines:", len(recent))
print("LSTM and XGBoost agree:", (recent["lstm"] == recent["xgb"]).sum())
print("News silent:", (recent["news"] == 0).sum())
all_three = (recent["lstm"] == recent["xgb"]) & (recent["xgb"] == recent["news"])
print("All three agree:", all_three.sum())
print()
print(recent.tail(5).to_string(index=False))
