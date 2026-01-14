import numpy as np
import pandas as pd
from app.checks.base import FindingOut


def run_distribution_checks(df: pd.DataFrame) -> list[FindingOut]:
    findings: list[FindingOut] = []
    num = df.select_dtypes(include=[np.number])

    if num.empty:
        return findings

    # Robust outliers via MAD z-score
    for col in num.columns:
        s = num[col].dropna().astype(float)
        if len(s) < 50:
            continue
        med = float(np.median(s))
        mad = float(np.median(np.abs(s - med))) or 0.0
        if mad == 0.0:
            continue

        robust_z = 0.6745 * (s - med) / mad
        outlier_mask = np.abs(robust_z) >= 6.0
        out_count = int(outlier_mask.sum())
        if out_count > 0:
            rate = out_count / len(s)
            findings.append(
                FindingOut(
                    finding_type="distribution",
                    issue_name="Numeric outliers detected (robust MAD)",
                    severity="high" if rate > 0.02 else "medium",
                    confidence=0.85,
                    description="Extreme numeric values can destabilize training, scaling, and loss functions.",
                    evidence={
                        "column": col,
                        "outlier_count": out_count,
                        "outlier_rate": float(rate),
                        "examples": s[outlier_mask].head(5).tolist(),
                    },
                )
            )

    return findings
