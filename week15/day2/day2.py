import pandas as pd

votes = pd.read_csv("data/eurusd_week15_votes.csv")


def agree_veto(row):
    if row["lstm"] != row["xgb"]:
        return 0  # price models argue
    if row["news"] == -row["xgb"]:
        return 0  # news vetoes
    return row["xgb"]


def majority(row):
    total = row["lstm"] + row["xgb"] + row["news"]
    if total > 0:
        return 1
    if total < 0:
        return -1
    return 0


votes["main"] = votes.apply(agree_veto, axis=1)
votes["compare"] = votes.apply(majority, axis=1)
votes.to_csv("data/eurusd_week15_signals.csv", index=False)

recent = votes[votes["has_headlines"]]
for title, table in [("All days", votes), ("Headline days", recent)]:
    print(f"\n{title}: {len(table)}")
    for rule in ["main", "compare"]:
        up = (table[rule] == 1).sum()
        down = (table[rule] == -1).sum()
        none = (table[rule] == 0).sum()
        print(f"  {rule:8} UP {up:4}  DOWN {down:4}  NO TRADE {none:4}")

print()
print(
    recent[["trade_date", "lstm", "xgb", "news", "main", "compare"]]
    .tail(5)
    .to_string(index=False)
)
