import json
from collections import Counter

PATH = "data/ember/subset_raw.jsonl"

labels = Counter()
months = Counter()
first_row = None
first_labeled = None
n = 0

with open(PATH, "r", encoding="utf-8") as f:
    for line in f:
        row = json.loads(line)
        n += 1
        if first_row is None:
            first_row = row
        labels[row.get("label")] += 1
        months[str(row.get("appeared"))] += 1
        if first_labeled is None and row.get("label") in (0, 1):
            first_labeled = row

print(f"rows read: {n:,}\n")

print("TOP-LEVEL KEYS (the 'sections' of one folder):")
print(list(first_row.keys()), "\n")

print("LABEL COUNTS  (0 = benign, 1 = malware, -1 = unlabeled):")
for k in sorted(labels, key=lambda x: str(x)):
    print(f"  {k!s:>3} : {labels[k]:>6,}  ({labels[k] / n:.1%})")
print()

print("APPEARED (month the file was first seen):")
for m in sorted(months):
    print(f"  {m} : {months[m]:,}")
print()

row = first_labeled
if row:
    print("ONE LABELED ROW, features you already know from Day 2:")
    print("  label            :", row["label"])
    print("  general          :", row.get("general"))
    secs = row.get("section", {}).get("sections", [])
    print("  number of sections:", len(secs))
    for s in secs[:5]:
        print(
            f"    {s.get('name')!s:<8} size {s.get('size')!s:>8}  entropy {s.get('entropy')}"
        )
    imps = row.get("imports", {})
    print("  imported DLLs    :", len(imps))
    print("  imported functions:", sum(len(v) for v in imps.values()))
