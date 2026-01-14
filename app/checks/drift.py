import numpy as np
import pandas as pd
from scipy.stats import ks_2samp
from app.checks.base import FindingOut


def population_stability_index(a: pd.Series, b: pd.Series, bins: int = 10) -> float:
    a = a.dropna().astype(float)
    b = b.dropna().astype(float)
    if len(a) < 50 or len(b) < 50:
        return 0.0

    quantiles = np.quantile(a, np.linspace(0, 1, bins + 1))
    quantiles = np.unique(quantiles)
    if len(quantiles) < 3:
        return 0.0

    a_counts, _ = np.histogram(a, bins=quantiles)
    b_counts, _ = np.histogram(b, bins=quantiles)

    a_pct = a_counts / max(a_counts.sum(), 1)
    b_pct = b_counts / max(b_counts.sum(), 1)

    eps = 1e-6
    psi = float(np.sum((a_pct - b_pct) * np.log((a_pct + eps) / (b_pct + eps))))
    return psi


def run_drift_checks(df_a: pd.DataFrame, df_b: pd.DataFrame) -> list[FindingOut]:
    findings: list[FindingOut] = []

    a_num = df_a.select_dtypes(include=[np.number])
    b_num = df_b.select_dtypes(include=[np.number])
    common_num = [c for c in a_num.columns if c in b_num.columns]

    for col in common_num[:50]:  # cap for performance
        psi = population_stability_index(df_a[col], df_b[col])
        if psi >= 0.2:
            # KS test as additional evidence
            aa = df_a[col].dropna()
            bb = df_b[col].dropna()
            p = 1.0
            if len(aa) >= 50 and len(bb) >= 50:
                p = float(ks_2samp(aa, bb).pvalue)
            findings.append(
                FindingOut(
                    finding_type="drift",
                    issue_name="Numeric distribution drift detected",
                    severity="high" if psi >= 0.5 else "medium",
                    confidence=0.85,
                    description="Feature distribution shift can break model assumptions and reduce performance.",
                    evidence={"column": col, "psi": psi, "ks_p_value": p},
                )
            )

    # Categorical drift
    a_cat = df_a.select_dtypes(exclude=[np.number])
    b_cat = df_b.select_dtypes(exclude=[np.number])
    common_cat = [c for c in a_cat.columns if c in b_cat.columns]

    for col in common_cat[:50]:
        a_freq = df_a[col].astype(str).value_counts(normalize=True).head(20)
        b_freq = df_b[col].astype(str).value_counts(normalize=True).head(20)
        delta = float((a_freq - b_freq).abs().fillna(0).sum())
        if delta >= 0.3:
            findings.append(
                FindingOut(
                    finding_type="drift",
                    issue_name="Categorical frequency drift detected",
                    severity="medium",
                    confidence=0.75,
                    description="Large category mix changes can degrade categorical encoders and learned associations.",
                    evidence={"column": col, "top20_l1_delta": delta},
                )
            )

    return findings
