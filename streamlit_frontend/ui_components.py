import pandas as pd
import streamlit as st

SEV_ORDER = {"low": 1, "medium": 2, "high": 3, "critical": 4}

def severity_badge(sev: str) -> str:
    sev = (sev or "").lower()
    color = {
        "low": "#6B7280",
        "medium": "#D97706",
        "high": "#DC2626",
        "critical": "#7F1D1D",
    }.get(sev, "#6B7280")
    return f"<span style='background:{color};color:white;padding:2px 8px;border-radius:999px;font-size:12px'>{sev}</span>"

def findings_to_df(items: list[dict]) -> pd.DataFrame:
    rows = []
    for f in items:
        rows.append({
            "severity": f.get("severity"),
            "confidence": f.get("confidence"),
            "issue_name": f.get("issue_name"),
            "finding_type": f.get("finding_type"),
            "description": f.get("description"),
        })
    df = pd.DataFrame(rows)
    if not df.empty:
        df["sev_rank"] = df["severity"].map(lambda x: SEV_ORDER.get(str(x).lower(), 0))
        df = df.sort_values(["sev_rank", "confidence"], ascending=[False, False]).drop(columns=["sev_rank"])
    return df

def render_plain_english_report(report_payload: dict) -> None:
    """
    Expects backend shape:
    {
      "audit_id": ...,
      "report": { executive_summary, key_risks, recommended_actions, ... },
      "model_metadata": { provider, model, mode, llm_enabled }
    }
    """
    report = report_payload.get("report") or {}
    meta = report_payload.get("model_metadata") or {}

    st.subheader("LLM Audit Report (Plain English)")
    st.caption(f"Provider: {meta.get('provider')} | Model: {meta.get('model')} | Mode: {meta.get('mode')}")

    exec_sum = report.get("executive_summary", "")
    if exec_sum:
        st.markdown(f"**Executive summary**\n\n{exec_sum}")
    else:
        st.info("No executive summary returned.")

    key_risks = report.get("key_risks") or []
    if key_risks:
        st.markdown("**Key risks**")
        for r in key_risks:
            st.markdown(f"- {r}")

    actions = report.get("recommended_actions") or []
    if actions:
        st.markdown("**Recommended actions (highest impact first)**")
        for i, a in enumerate(actions, start=1):
            st.markdown(f"{i}. {a}")

    questions = report.get("questions_for_data_owner") or []
    if questions:
        st.markdown("**Questions to ask the data owner**")
        for q in questions:
            st.markdown(f"- {q}")

def render_findings_table(findings: list[dict]) -> None:
    if not findings:
        st.info("No findings returned.")
        return

    df = findings_to_df(findings)

    st.subheader("Deterministic Findings")
    st.dataframe(df, use_container_width=True, hide_index=True)

    st.markdown("**Top issues (quick view)**")
    top = findings[:8]
    for f in top:
        sev = f.get("severity", "low")
        issue = f.get("issue_name", "Unknown issue")
        conf = f.get("confidence", 0)
        desc = f.get("description", "")
        st.markdown(
            f"{severity_badge(sev)} <b>{issue}</b> "
            f"<span style='color:#6B7280'>(confidence={conf:.2f})</span><br/>"
            f"<span style='color:#374151'>{desc}</span>",
            unsafe_allow_html=True
        )
