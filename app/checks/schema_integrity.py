import numpy as np
import pandas as pd
from app.checks.base import FindingOut


def run_schema_integrity_checks(df: pd.DataFrame, pk_column: str | None = None) -> list[FindingOut]:
    findings: list[FindingOut] = []

    # Missingness
    miss_rate = df.isna().mean()
    high_miss = miss_rate[miss_rate >= 0.2].sort_values(ascending=False)
    if not high_miss.empty:
        findings.append(
            FindingOut(
                finding_type="schema_integrity",
                issue_name="High missingness in columns",
                severity="high" if (high_miss >= 0.5).any() else "medium",
                confidence=0.9,
                description="Some columns have substantial missing values which can bias training or break feature pipelines.",
                evidence={
                    "columns": high_miss.index.tolist(),
                    "missing_rate": {c: float(high_miss[c]) for c in high_miss.index},
                },
            )
        )

    # Duplicate rows
    dup_rows = int(df.duplicated().sum())
    if dup_rows > 0:
        rate = dup_rows / max(len(df), 1)
        findings.append(
            FindingOut(
                finding_type="schema_integrity",
                issue_name="Duplicate rows detected",
                severity="high" if rate > 0.05 else "medium",
                confidence=0.95,
                description="Duplicate records can distort distributions, inflate confidence, and leak into evaluation splits.",
                evidence={"duplicate_row_count": dup_rows, "duplicate_row_rate": float(rate)},
            )
        )

    # Duplicate primary keys
    if pk_column and pk_column in df.columns:
        dup_pk = int(df[pk_column].duplicated().sum())
        if dup_pk > 0:
            findings.append(
                FindingOut(
                    finding_type="schema_integrity",
                    issue_name="Duplicate primary keys detected",
                    severity="critical",
                    confidence=0.95,
                    description="Primary key collisions indicate data integrity issues (joins, merges, identity).",
                    evidence={"primary_key": pk_column, "duplicate_key_count": dup_pk},
                )
            )

    # Constant / near-constant columns
    for col in df.columns:
        s = df[col]
        nunique = int(s.nunique(dropna=True))
        if nunique <= 1:
            findings.append(
                FindingOut(
                    finding_type="schema_integrity",
                    issue_name="Constant column detected",
                    severity="low",
                    confidence=0.95,
                    description="Constant features add no predictive value and can cause issues in certain preprocessing steps.",
                    evidence={"column": col, "unique_count": nunique},
                )
            )
        else:
            top_freq = float(s.value_counts(dropna=True).iloc[0] / max(s.notna().sum(), 1))
            if top_freq >= 0.99:
                findings.append(
                    FindingOut(
                        finding_type="schema_integrity",
                        issue_name="Near-constant column detected",
                        severity="low",
                        confidence=0.8,
                        description="Near-constant features rarely help and can amplify noise.",
                        evidence={"column": col, "top_value_frequency": top_freq},
                    )
                )

    # High-cardinality categoricals
    obj_cols = df.select_dtypes(exclude=[np.number]).columns
    for col in obj_cols:
        uniq = int(df[col].nunique(dropna=True))
        if uniq >= 0.5 * max(len(df), 1) and uniq >= 50:
            findings.append(
                FindingOut(
                    finding_type="schema_integrity",
                    issue_name="High-cardinality categorical column",
                    severity="medium",
                    confidence=0.8,
                    description="High-cardinality categoricals can create sparse features, overfitting, and memory blowups.",
                    evidence={"column": col, "unique_count": uniq},
                )
            )

    return findings
