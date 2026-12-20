import json
from collections import Counter

for name in ["subset_raw", "subset_later"]:
    path = f"data/ember/{name}.jsonl"
    labels = Counter()
    months = Counter()
    n = 0
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            n += 1
            labels[row.get("label")] += 1
            months[str(row.get("appeared"))] += 1

    print(f"=== {name}  ({n:,} rows) ===")
    print("labels  :", {str(k): labels[k] for k in sorted(labels, key=str)})
    print("months  :", {m: months[m] for m in sorted(months)})
    print()
