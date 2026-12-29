"""Week 14 project, step 1: fetch about 3 months of older headlines from Google News RSS."""

import os
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

import pandas as pd

OUT = "data/headlines_gnews.csv"
DAYS_BACK, STEP, WAIT = 90, 3, 8  # days of history, days per request, seconds between


def fetch(start, end):
    query = f'"EUR/USD" after:{start:%Y-%m-%d} before:{end:%Y-%m-%d}'
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": query, "hl": "en-US", "gl": "US", "ceid": "US:en"}
    )
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        root = ET.fromstring(response.read())
    rows = []
    for item in root.iter("item"):
        source = (item.findtext("source") or "unknown").strip()
        title = (item.findtext("title") or "").strip().removesuffix(f" - {source}")
        date = item.findtext("pubDate")
        if title and date:
            when = parsedate_to_datetime(date).astimezone(timezone.utc)
            rows.append(
                {
                    "published_utc": when.isoformat(),
                    "source": source,
                    "title": title,
                    "link": item.findtext("link"),
                }
            )
    return rows


today = datetime.now(timezone.utc).date()
start = today - timedelta(days=DAYS_BACK)
rows, full = [], 0
while start <= today:
    end = start + timedelta(days=STEP)
    try:
        found = fetch(start, end)
    except Exception as error:  # stop at the first refusal instead of hammering
        print(f"Stopped at {start}: {type(error).__name__}: {error}")
        break
    print(f"from {start:%d %b}: {len(found)} headlines")
    full += len(found) >= 100
    rows += found
    start = end
    time.sleep(WAIT)

if not rows:
    raise SystemExit("No headlines came back. Paste everything above.")

df = pd.DataFrame(rows)
if os.path.exists(OUT):
    df = pd.concat([pd.read_csv(OUT), df], ignore_index=True)
df = df.drop_duplicates(subset="title").sort_values("published_utc")
df.to_csv(OUT, index=False)

when = pd.to_datetime(df["published_utc"], utc=True)
round_times = ((when.dt.minute == 0) & when.dt.hour.isin([7, 8])).mean()
print(f"\nSaved {len(df)} headlines covering {when.dt.date.nunique()} days to {OUT}")
print(f"Requests that hit the 100 limit: {full}")
print(f"Headlines stamped exactly 07:00 or 08:00: {round_times:.0%}")
print("\nTop sources:")
print(df["source"].value_counts().head(8).to_string())
