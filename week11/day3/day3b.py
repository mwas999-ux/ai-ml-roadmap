"""Week 11 Day 3, part 2: remove double zones and find each first return."""

import pandas as pd

df = pd.read_csv("data/eurusd_features.csv", index_col="Date", parse_dates=True)
zones = pd.read_csv("data/eurusd_zones.csv", parse_dates=["zone_date", "known_date"])
zones = zones[zones["indecision"]].sort_values("known_date")


def first_return(zone):
    """First day AFTER the zone is known on which price reaches it again."""
    later = df[df.index > zone["known_date"]]
    if zone["type"] == "demand":
        touched = later[later["Low"] <= zone["high"]]
    else:
        touched = later[later["High"] >= zone["low"]]
    return None if touched.empty else touched.index[0]


kept, skipped = [], 0
for zone in zones.to_dict("records"):
    zone["tap_date"] = first_return(zone)
    # A double: same type, prices overlap, and the older zone is still unvisited
    double = any(
        old["type"] == zone["type"]
        and old["low"] <= zone["high"]
        and zone["low"] <= old["high"]
        and (old["tap_date"] is None or old["tap_date"] > zone["known_date"])
        for old in kept
    )
    if double:
        skipped += 1
        continue

    zone["result"] = "not visited"
    if zone["tap_date"] is not None:
        close = df.loc[zone["tap_date"], "Close"]
        if zone["type"] == "demand":
            broke = close < zone["low"]
        else:
            broke = close > zone["high"]
        zone["result"] = "broke" if broke else "held"
    kept.append(zone)

table = pd.DataFrame(kept)
table.to_csv("data/eurusd_taps.csv", index=False)

print(f"Zones in: {len(zones)}   doubles removed: {skipped}   kept: {len(table)}")
print("\nWhat happened on the first return day (by that day's close)")
print(pd.crosstab(table["type"], table["result"], margins=True, margins_name="total"))
print("\nNewest 5 first returns")
visited = table.dropna(subset=["tap_date"]).sort_values("tap_date").tail(5)
print(
    visited[["type", "zone_date", "tap_date", "low", "high", "result"]].to_string(
        index=False
    )
)
