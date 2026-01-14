import time
import streamlit as st

from client import (
    ApiError,
    upload_dataset,
    list_datasets,
    list_versions,
    start_audit,
    get_audit_status,
    get_audit_findings,
    get_audit_report,
    compare_versions,
)
from ui_components import render_findings_table, render_plain_english_report

st.set_page_config(page_title="Dataset Auditor", layout="wide")

st.title("Dataset Auditor")
st.caption("Internal ML data quality auditing tool (FastAPI backend + deterministic checks + Groq LLM narrative).")

# Sidebar navigation
page = st.sidebar.radio("Navigation", ["Upload & Profile", "Run Audit", "Compare Versions (Drift)"])

# Basic state
if "last_upload" not in st.session_state:
    st.session_state["last_upload"] = None  # {dataset_id, version_id, ...}
if "last_audit_id" not in st.session_state:
    st.session_state["last_audit_id"] = None

def show_error(e: Exception):
    st.error(str(e))

# -------------------------
# Page: Upload
# -------------------------
if page == "Upload & Profile":
    st.header("Upload Dataset")
    st.write("Create a new dataset or add a version to an existing dataset by uploading a file.")

    with st.form("upload_form"):
        name = st.text_input("Dataset Name", value="synthetic_bad")
        version_tag = st.text_input("Version Tag", value="v1")
        up = st.file_uploader("Dataset File", type=["csv", "json", "jsonl"])
        submitted = st.form_submit_button("Upload")

    if submitted:
        if not up:
            st.warning("Please select a file.")
        else:
            try:
                resp = upload_dataset(name=name, version_tag=version_tag, file_bytes=up.getvalue(), filename=up.name)
                st.success("Upload successful.")
                st.session_state["last_upload"] = {
                    "dataset_id": resp["dataset"]["id"],
                    "version_id": resp["version"]["id"],
                    "dataset_name": resp["dataset"]["name"],
                    "version_tag": resp["version"]["version_tag"],
                }

                col1, col2 = st.columns(2)
                with col1:
                    st.subheader("Upload Summary")
                    st.write(f"Dataset: **{resp['dataset']['name']}** (id={resp['dataset']['id']})")
                    st.write(f"Version: **{resp['version']['version_tag']}** (id={resp['version']['id']})")
                    st.write(f"File SHA256: `{resp['version'].get('file_sha256','')}`")

                with col2:
                    st.subheader("Next Step")
                    if st.button("Run Audit on this Version"):
                        st.session_state["last_audit_target_version_id"] = resp["version"]["id"]
                        st.session_state["nav_to_audit"] = True

                with st.expander("Schema Snapshot (JSON)", expanded=False):
                    st.json(resp.get("schema_snapshot"))

                with st.expander("Profile Summary (JSON)", expanded=False):
                    st.json(resp.get("profile_summary"))

            except ApiError as e:
                show_error(e)

    if st.session_state.get("nav_to_audit"):
        st.session_state["nav_to_audit"] = False
        st.info("Go to **Run Audit** page from the sidebar. Version id is preselected if available.")

    last = st.session_state.get("last_upload")
    if last:
        st.sidebar.markdown("### Last upload")
        st.sidebar.write(f"Dataset: {last['dataset_name']} (id {last['dataset_id']})")
        st.sidebar.write(f"Version: {last['version_tag']} (id {last['version_id']})")

# -------------------------
# Page: Run Audit
# -------------------------
elif page == "Run Audit":
    st.header("Run Audit")
    st.write("Select a dataset version, run deterministic checks, then view the Groq LLM report in plain English.")

    # Load datasets
    try:
        ds = list_datasets().get("items", [])
    except ApiError as e:
        show_error(e)
        ds = []

    ds_options = {f"{d['name']} (id={d['id']})": d["id"] for d in ds}
    default_ds_label = None
    last_upload = st.session_state.get("last_upload")
    if last_upload:
        for label, did in ds_options.items():
            if did == last_upload["dataset_id"]:
                default_ds_label = label
                break

    dataset_label = st.selectbox("Dataset", options=list(ds_options.keys()) if ds_options else [], index=(list(ds_options.keys()).index(default_ds_label) if default_ds_label in ds_options else 0) if ds_options else 0)
    dataset_id = ds_options.get(dataset_label) if dataset_label else None

    versions = []
    if dataset_id:
        try:
            versions = list_versions(dataset_id).get("items", [])
        except ApiError as e:
            show_error(e)

    ver_options = {f"{v['version_tag']} (id={v['id']})": v["id"] for v in versions}
    default_ver_label = None
    if last_upload and ver_options:
        for label, vid in ver_options.items():
            if vid == last_upload["version_id"]:
                default_ver_label = label
                break

    version_label = st.selectbox("Version", options=list(ver_options.keys()) if ver_options else [], index=(list(ver_options.keys()).index(default_ver_label) if default_ver_label in ver_options else 0) if ver_options else 0)
    version_id = ver_options.get(version_label) if version_label else None

    colA, colB = st.columns(2)
    with colA:
        label_col = st.text_input("Label column (optional)", value="label")
    with colB:
        pk_col = st.text_input("Primary key (optional)", value="id")

    run = st.button("Start Audit", disabled=not bool(version_id))

    if run and version_id:
        try:
            resp = start_audit(version_id, label_column=label_col.strip() or None, primary_key=pk_col.strip() or None)
            audit_id = resp.get("audit_id")
            st.session_state["last_audit_id"] = audit_id
            st.success(f"Audit started. audit_id={audit_id}")
        except ApiError as e:
            show_error(e)

    audit_id = st.session_state.get("last_audit_id")
    if audit_id:
        st.divider()
        st.subheader(f"Audit {audit_id}")

        # Poll status
        with st.spinner("Polling audit status..."):
            status = None
            for _ in range(60):  # up to ~60 seconds
                try:
                    status = get_audit_status(audit_id)
                except ApiError as e:
                    show_error(e)
                    break
                if status.get("status") in ("COMPLETED", "FAILED"):
                    break
                time.sleep(1)

        if status:
            st.write(f"Status: **{status.get('status')}**")
            score = status.get("overall_risk_score")
            if score is not None:
                st.metric("Overall Risk Score", f"{score:.1f} / 100")

            if status.get("status") == "FAILED":
                st.error("Audit failed. Check backend logs.")
            elif status.get("status") == "COMPLETED":
                try:
                    findings_payload = get_audit_findings(audit_id)
                    report_payload = get_audit_report(audit_id)
                    findings = findings_payload.get("items", [])

                    # Plain English report first (primary requirement)
                    render_plain_english_report(report_payload)

                    st.divider()
                    render_findings_table(findings)

                    with st.expander("Technical View: Raw JSON (Report + Findings)", expanded=False):
                        st.json({"status": status, "report": report_payload, "findings": findings_payload})

                except ApiError as e:
                    show_error(e)

# -------------------------
# Page: Compare Versions
# -------------------------
else:
    st.header("Compare Versions (Drift)")
    st.write("Compare two dataset version IDs and view drift findings (numeric PSI/KS and categorical frequency drift).")

    col1, col2 = st.columns(2)
    with col1:
        version_a = st.number_input("Version A ID", min_value=1, step=1, value=1)
    with col2:
        version_b = st.number_input("Version B ID", min_value=1, step=1, value=2)

    if st.button("Compare"):
        try:
            resp = compare_versions(int(version_a), int(version_b))
            st.success("Comparison complete.")

            drift = resp.get("drift_findings", [])
            if not drift:
                st.info("No drift findings returned (or below thresholds).")
            else:
                st.subheader("Drift Findings")
                st.dataframe(drift, use_container_width=True, hide_index=True)

            with st.expander("Raw JSON", expanded=False):
                st.json(resp)

        except ApiError as e:
            show_error(e)
