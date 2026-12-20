import hashlib
import math
import re
import sys
from collections import Counter


def entropy(data):
    """0 = all the same byte, 8 = perfectly random."""
    if not data:
        return 0.0
    counts = Counter(data)
    n = len(data)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


def peek(path):
    with open(path, "rb") as f:
        data = f.read()

    strings = re.findall(rb"[ -~]{6,}", data)  # readable runs of 6+ chars

    print(f"file          : {path}")
    print(f"size (bytes)  : {len(data):,}")
    print(f"sha256        : {hashlib.sha256(data).hexdigest()[:16]}...")
    print(f"starts with   : {data[:2]!r}  (b'MZ' = Windows program)")
    print(f"entropy       : {entropy(data):.2f} / 8")
    print(f"readable strs : {len(strings):,}")
    print(f"first 3 strs  : {[s[:40].decode() for s in strings[:3]]}")
    print()


if __name__ == "__main__":
    for p in sys.argv[1:]:
        peek(p)
