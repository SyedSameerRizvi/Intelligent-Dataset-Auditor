import numpy as np
import pandas as pd
from sklearn.feature_selection import mutual_info_classif
from app.checks.base import FindingOut


def run_supervised_checks(df: pd.DataFrame, label_col: str) -> list[FindingOut]:
    findings: list[FindingOut] = []
    if label_col not in df.columns:
        return findings

    y = df[label_col]
    y_nonnull = y.dropna()
    if y_nonnull.empty:
        return findings

    # Class imbalance (classification heuristic)
    vc = y_nonnull.value_counts(normalize=True)
    if len(vc) >= 2:
        top = float(vc.iloc[0])
        if top >= 0.9:
            findings.append(
                FindingOut(
                    finding_type="supervised",
                    issue_name="Severe class imbalance",
                    severity="high",
                    confidence=0.9,
                    description="Severe imbalance can cause misleading accuracy and poor minority-class performance.",
                    evidence={"label": label_col, "class_distribution": {str(k): float(v) for k, v in vc.items()}},
                )
            )

    # Leakage heuristic: mutual information with label for numeric features
    X = df.drop(columns=[label_col])
    num = X.select_dtypes(include=[np.number]).copy()
    if len(num.columns) >= 1 and len(y_nonnull) >= 100:
        aligned = df[[label_col] + num.columns.tolist()].dropna()
        if len(aligned) >= 100:
            y2 = aligned[label_col]
            X2 = aligned[num.columns]
            # Only for discrete labels; if continuous this is less meaningful.
            try:
                mi = mutual_info_classif(X2.values, y2.astype("category").cat.codes.values, discrete_features=False)
                mi_by_col = {c: float(v) for c, v in zip(X2.columns, mi)}
                suspicious = {c: v for c, v in mi_by_col.items() if v >= 0.5}
                if suspicious:
                    findings.append(
                        FindingOut(
                            finding_type="supervised",
                            issue_name="Potential label leakage (high mutual information)",
                            severity="critical",
                            confidence=0.75,
                            description="Some features appear unusually predictive of the label and may leak target information.",
                            evidence={"label": label_col, "mutual_information": suspicious},
                        )
                    )
            except Exception:
                # Keep system robust; do not fail audit due to MI edge cases.
                pass

    return findings
