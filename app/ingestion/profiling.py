import json
import pandas as pd
import numpy as np


def infer_schema(df: pd.DataFrame) -> dict:
    schema = []
    for col in df.columns:
        s = df[col]
        schema.append(
            {
                "name": col,
                "inferred_dtype": str(s.dtype),
                "non_null_count": int(s.notna().sum()),
                "null_count": int(s.isna().sum()),
                "unique_count": int(s.nunique(dropna=True)),
                "example_values": _example_values(s),
            }
        )
    return {"row_count": int(len(df)), "column_count": int(df.shape[1]), "columns": schema}


def profile_summary(df: pd.DataFrame) -> dict:
    missing_by_col = df.isna().mean().to_dict()
    dup_rows = int(df.duplicated().sum())

    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    cat_cols = [c for c in df.columns if c not in numeric_cols]

    return {
        "missing_rate_by_column": {k: float(v) for k, v in missing_by_col.items()},
        "duplicate_row_count": dup_rows,
        "numeric_columns": numeric_cols,
        "categorical_columns": cat_cols,
    }


def dumps(obj: dict) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def _example_values(series: pd.Series, k: int = 5) -> list:
    vals = series.dropna().astype(str).unique().tolist()
    return vals[:k]
