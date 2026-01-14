import numpy as np
import pandas as pd
from pathlib import Path

Path("scripts_out").mkdir(exist_ok=True)

# Dataset with missingness + duplicates + outliers + leakage-ish column
n = 800
rng = np.random.default_rng(7)

df = pd.DataFrame(
    {
        "id": np.arange(n),
        "age": rng.normal(35, 12, size=n).round(0),
        "income": rng.normal(60000, 15000, size=n),
        "city": rng.choice(["A", "B", "C"], size=n, p=[0.7, 0.2, 0.1]),
        "label": rng.choice([0, 1], size=n, p=[0.93, 0.07]),
    }
)

# Missingness
df.loc[rng.choice(n, size=200, replace=False), "income"] = np.nan

# Outliers
df.loc[rng.choice(n, size=10, replace=False), "income"] = 500000

# Duplicate rows
df = pd.concat([df, df.iloc[:30]], ignore_index=True)

# Leakage-ish column: label copy
df["label_copy"] = df["label"]

df.to_csv("scripts_out/bad_dataset_v1.csv", index=False)

# Drifted version
df2 = df.copy()
df2["income"] = df2["income"].fillna(df2["income"].median()) * 1.25
df2["city"] = rng.choice(["A", "B", "C", "D"], size=len(df2), p=[0.4, 0.3, 0.2, 0.1])
df2.to_csv("scripts_out/bad_dataset_v2.csv", index=False)

print("Wrote scripts_out/bad_dataset_v1.csv and scripts_out/bad_dataset_v2.csv")
