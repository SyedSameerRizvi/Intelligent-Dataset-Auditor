import os
import requests
from dotenv import load_dotenv

# ------------------------------------------------------------
# Environment & configuration
# ------------------------------------------------------------
load_dotenv()

# IMPORTANT: use 127.0.0.1 to avoid Windows proxy / WinHTTP issues
DEFAULT_BASE = "http://127.0.0.1:8000/v1"
API_BASE = os.getenv("DATASET_AUDITOR_API_BASE_URL", DEFAULT_BASE).rstrip("/")

# ------------------------------------------------------------
# Requests session (proxy-safe)
# ------------------------------------------------------------
session = requests.Session()

# Disable all environment / system proxy resolution
session.trust_env = False
session.proxies = {
    "http": None,
    "https": None,
}

# ------------------------------------------------------------
# Errors
# ------------------------------------------------------------
class ApiError(RuntimeError):
    pass


def _raise_for_status(resp: requests.Response) -> None:
    if resp.ok:
        return
    try:
        detail = resp.json()
    except Exception:
        detail = resp.text
    raise ApiError(f"{resp.status_code} {resp.reason}: {detail}")

# ------------------------------------------------------------
# Dataset APIs
# ------------------------------------------------------------
def upload_dataset(
    name: str,
    version_tag: str,
    file_bytes: bytes,
    filename: str,
) -> dict:
    url = f"{API_BASE}/datasets/upload"
    params = {"name": name, "version_tag": version_tag}
    files = {
        "file": (filename, file_bytes, "text/csv")
    }

    resp = session.post(
        url,
        params=params,
        files=files,
        timeout=60,
    )
    _raise_for_status(resp)
    return resp.json()


def list_datasets(limit: int = 50, offset: int = 0) -> dict:
    url = f"{API_BASE}/datasets"
    resp = session.get(
        url,
        params={"limit": limit, "offset": offset},
        timeout=30,
    )
    _raise_for_status(resp)
    return resp.json()


def list_versions(dataset_id: int, limit: int = 50, offset: int = 0) -> dict:
    url = f"{API_BASE}/datasets/{dataset_id}/versions"
    resp = session.get(
        url,
        params={"limit": limit, "offset": offset},
        timeout=30,
    )
    _raise_for_status(resp)
    return resp.json()

# ------------------------------------------------------------
# Audit APIs
# ------------------------------------------------------------
def start_audit(
    version_id: int,
    label_column: str | None = None,
    primary_key: str | None = None,
) -> dict:
    url = f"{API_BASE}/audits/start/{version_id}"
    payload: dict = {}

    if label_column:
        payload["label_column"] = label_column
    if primary_key:
        payload["primary_key"] = primary_key

    resp = session.post(
        url,
        json=payload,
        timeout=60,
    )
    _raise_for_status(resp)
    return resp.json()


def get_audit_status(audit_id: int) -> dict:
    url = f"{API_BASE}/audits/{audit_id}/status"
    resp = session.get(url, timeout=30)
    _raise_for_status(resp)
    return resp.json()


def get_audit_findings(audit_id: int) -> dict:
    url = f"{API_BASE}/audits/{audit_id}/findings"
    resp = session.get(url, timeout=60)
    _raise_for_status(resp)
    return resp.json()


def get_audit_report(audit_id: int) -> dict:
    url = f"{API_BASE}/audits/{audit_id}/report"
    resp = session.get(url, timeout=60)
    _raise_for_status(resp)
    return resp.json()

# ------------------------------------------------------------
# Compare APIs
# ------------------------------------------------------------
def compare_versions(version_a_id: int, version_b_id: int) -> dict:
    url = f"{API_BASE}/compare/versions"
    resp = session.get(
        url,
        params={
            "version_a_id": version_a_id,
            "version_b_id": version_b_id,
        },
        timeout=60,
    )
    _raise_for_status(resp)
    return resp.json()
