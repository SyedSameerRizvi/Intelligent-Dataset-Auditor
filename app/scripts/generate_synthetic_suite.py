from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

OUT = Path("scripts_out")
OUT.mkdir(exist_ok=True)

rng = np.random.default_rng(42)


def _save(df: pd.DataFrame, name: str) -> None:
    df.to_csv(OUT / name, index=False)
    print(f"Wrote {OUT / name}")


def make_clean(n: int = 1000) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": np.arange(n),
            "age": rng.integers(18, 70, size=n),
            "income": rng.normal(60000, 12000, size=n).round(2),
            "city": rng.choice(["A", "B", "C"], size=n, p=[0.5, 0.3, 0.2]),
            "label": rng.choice([0, 1], size=n, p=[0.5, 0.5]),
        }
    )


def make_missingness(n: int = 1000) -> pd.DataFrame:
    df = make_clean(n)
    idx = rng.choice(n, size=int(0.35 * n), replace=False)
    df.loc[idx, "income"] = np.nan
    return df


def make_duplicates(n: int = 1000) -> pd.DataFrame:
    df = make_clean(n)
    df = pd.concat([df, df.iloc[:80]], ignore_index=True)
    return df


def make_pk_duplicates(n: int = 1000) -> pd.DataFrame:
    df = make_clean(n)
    # force id collision
    df.loc[:20, "id"] = 1
    return df


def make_outliers(n: int = 1000) -> pd.DataFrame:
    df = make_clean(n)
    idx = rng.choice(n, size=15, replace=False)
    df.loc[idx, "income"] = 500000
    return df


def make_imbalance(n: int = 1000) -> pd.DataFrame:
    df = make_clean(n)
    df["label"] = rng.choice([0, 1], size=n, p=[0.95, 0.05])
    return df


def make_leakage(n: int = 1000) -> pd.DataFrame:
    df = make_imbalance(n)
    df["label_copy"] = df["label"]
    return df


def make_drift_pair(n: int = 1000) -> tuple[pd.DataFrame, pd.DataFrame]:
    base = make_clean(n)
    drifted = base.copy()
    drifted["income"] = drifted["income"].fillna(drifted["income"].median()) * 1.25
    drifted["city"] = rng.choice(["A", "B", "C", "D"], size=n, p=[0.4, 0.3, 0.2, 0.1])
    return base, drifted


if __name__ == "__main__":
    _save(make_clean(), "clean.csv")
    _save(make_missingness(), "missingness.csv")
    _save(make_duplicates(), "duplicates.csv")
    _save(make_pk_duplicates(), "pk_duplicates.csv")
    _save(make_outliers(), "outliers.csv")
    _save(make_imbalance(), "imbalance.csv")
    _save(make_leakage(), "leakage.csv")

    a, b = make_drift_pair()
    _save(a, "drift_a.csv")
    _save(b, "drift_b.csv")