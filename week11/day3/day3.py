"""Week 11 Day 3, part 1: find supply and demand zones and count them."""

import pandas as pd

STRONG = 1.5  # our choice: strong candle = body 1.5x the recent average
INDECISION = 0.5  # our choice: indecision candle = body at most half its range

df = pd.read_csv("data/eurusd_features.csv", index_col="Date", parse_dates=True)
body = (df["Close"] - df["Open"]).abs()
size = df["High"] - df["Low"]
usual = body.rolling(20).mean().shift(1)  # average of the 20 candles BEFORE

zones = []
# i is candle 3: the first day we can know the zone exists
for i in range(2, len(df)):
    one, two, three = df.iloc[i - 2], df.iloc[i - 1], df.iloc[i]
    if not body.iloc[i - 1] >= STRONG * usual.iloc[i - 1]:
        continue  # candle 2 was not strong (or not enough history)

    if two["Close"] > two["Open"] and three["Low"] > one["High"]:
        kind = "demand"  # strong up move that left a gap
    elif two["Close"] < two["Open"] and three["High"] < one["Low"]:
        kind = "supply"  # strong down move that left a gap
    else:
        continue

    zones.append(
        {
            "zone_date": df.index[i - 2].date(),
            "known_date": df.index[i].date(),
            "type": kind,
            "low": round(one["Low"], 5),
            "high": round(one["High"], 5),
            "indecision": bool(body.iloc[i - 2] <= INDECISION * size.iloc[i - 2]),
        }
    )

columns = ["zone_date", "known_date", "type", "low", "high", "indecision"]
zones = pd.DataFrame(zones, columns=columns)
zones.to_csv("data/eurusd_zones.csv", index=False)

strict = zones[zones["indecision"].astype(bool)]
print(f"Days checked: {len(df)}")
for name, table in [
    ("Any candle before the move", zones),
    ("Indecision candle only", strict),
]:
    demand = int((table["type"] == "demand").sum())
    supply = int((table["type"] == "supply").sum())
    print(f"{name}: {len(table)} zones ({demand} demand, {supply} supply)")

print("\nNewest 5 zones")
print(zones.tail(5).to_string(index=False))
