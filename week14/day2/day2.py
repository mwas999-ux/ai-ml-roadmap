"""Week 14 Day 2: collect forex headlines with their publish times and keep them."""

import os
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import pandas as pd

OUT = "data/headlines.csv"
FEEDS = {
    "fxstreet": "https://www.fxstreet.com/rss/news",
    "ecb": "https://www.ecb.europa.eu/rss/press.html",
    "fed": "https://www.federalreserve.gov/feeds/press_monetary.xml",
}


def utc_time(text):
    """Turn the feed's date text into a UTC time."""
    when = parsedate_to_datetime(text)
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return when.astimezone(timezone.utc)


def read_feed(source, url):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        root = ET.fromstring(response.read().strip())
    saved = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rows = []
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        date = item.findtext("pubDate")
        if title and link and date:
            rows.append(
                {
                    "published_utc": utc_time(date.strip()).isoformat(),
                    "saved_utc": saved,
                    "source": source,
                    "title": title,
                    "link": link,
                }
            )
    return rows


new_rows = []
for source, url in FEEDS.items():
    try:
        rows = read_feed(source, url)
    except Exception as error:  # one broken feed must not stop the others
        print(f"{source:14} FAILED: {type(error).__name__}: {error}")
        continue
    if not rows:
        print(f"{source:14} 0 headlines")
        continue
    times = sorted(row["published_utc"] for row in rows)
    print(f"{source:14} {len(rows):3} headlines, {times[0][:16]} to {times[-1][:16]}")
    new_rows += rows

if not new_rows:
    raise SystemExit("Nothing collected. Paste the lines above.")

os.makedirs("data", exist_ok=True)
old = pd.read_csv(OUT) if os.path.exists(OUT) else pd.DataFrame()
both = pd.concat([old, pd.DataFrame(new_rows)], ignore_index=True)
both = both.drop_duplicates(subset="link", keep="first")  # keep first time seen
both.sort_values("published_utc").to_csv(OUT, index=False)

print(f"\nNew this run: {len(both) - len(old)}. Total saved: {len(both)}")
print("\nNewest 5:")
for row in both.sort_values("published_utc").tail(5).itertuples():
    print(f"{row.published_utc[:16]}  {row.source:14} {row.title[:70]}")
