import math
import sys
from collections import Counter

import pefile


def entropy(data):
    if not data:
        return 0.0
    counts = Counter(data)
    n = len(data)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


def pe_features(path):
    pe = pefile.PE(path)

    print(f"file             : {path}")
    print(f"number of sections: {len(pe.sections)}")
    for s in pe.sections:
        name = s.Name.rstrip(b"\x00").decode(errors="replace")
        print(
            f"  {name:<8} size {s.SizeOfRawData:>8,}  entropy {entropy(s.get_data()):.2f}"
        )

    imports = {}
    if hasattr(pe, "DIRECTORY_ENTRY_IMPORT"):
        for entry in pe.DIRECTORY_ENTRY_IMPORT:
            dll = entry.dll.decode(errors="replace")
            imports[dll] = len(entry.imports)

    print(f"imported DLLs    : {len(imports)}")
    print(f"imported functions: {sum(imports.values())}")
    print(f"first 5 DLLs     : {list(imports)[:5]}")
    print(f"size of image    : {pe.OPTIONAL_HEADER.SizeOfImage:,}")
    print()


if __name__ == "__main__":
    for p in sys.argv[1:]:
        pe_features(p)
