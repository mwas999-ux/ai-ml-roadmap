import sys

import pandas as pd

for path in sys.argv[1:]:
    df = pd.read_csv(path)
    print(f"=== {path} ===")
    print("rows, columns :", df.shape)
    print("column names  :", list(df.columns))
    for col in df.columns:
        if df[col].nunique() <= 5:
            print(f"values of '{col}':")
            print(df[col].value_counts(dropna=False).to_string())
    print("first row     :", {c: str(v)[:60] for c, v in df.iloc[0].items()})
    print()
