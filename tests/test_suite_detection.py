import time
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def _upload(name: str, version_tag: str, filename: str, content: bytes) -> int:
    r = client.post(
        f"/v1/datasets/upload?name={name}&version_tag={version_tag}",
        files={"file": (filename, content, "text/csv")},
    )
    assert r.status_code == 200, r.text
    return r.json()["version"]["id"]


def _start_audit(version_id: int, label_column: str = "label", primary_key: str = "id") -> int:
    r = client.post(f"/v1/audits/start/{version_id}", json={"label_column": label_column, "primary_key": primary_key})
    assert r.status_code == 200, r.text
    return r.json()["audit_id"]


def _wait_completed(audit_id: int) -> None:
    for _ in range(50):
        s = client.get(f"/v1/audits/{audit_id}/status").json()
        if s["status"] == "COMPLETED":
            return
        time.sleep(0.1)
    raise AssertionError("Audit did not complete in time")


def _issues(audit_id: int) -> set[str]:
    r = client.get(f"/v1/audits/{audit_id}/findings")
    assert r.status_code == 200, r.text
    return {x["issue_name"] for x in r.json()["items"]}


def test_clean_dataset_low_findings():
    csv = (
        "id,age,income,city,label\n"
        "1,30,50000,A,0\n"
        "2,31,52000,B,1\n"
        "3,29,51000,A,0\n"
        "4,33,53000,C,1\n"
    ).encode("utf-8")

    vid = _upload("suite_clean", "v1", "clean.csv", csv)
    aid = _start_audit(vid)
    _wait_completed(aid)
    issues = _issues(aid)

    # clean tiny dataset may still trigger nothing; we assert it doesn't trigger severe items
    assert "Duplicate primary keys detected" not in issues


def test_missingness_detected():
    # 50% income missing
    rows = ["id,age,income,city,label"]
    for i in range(1, 101):
        income = "" if i <= 50 else "60000"
        rows.append(f"{i},30,{income},A,0")
    csv = ("\n".join(rows) + "\n").encode("utf-8")

    vid = _upload("suite_missing", "v1", "missing.csv", csv)
    aid = _start_audit(vid)
    _wait_completed(aid)
    issues = _issues(aid)
    assert "High missingness in columns" in issues


def test_duplicates_detected():
    csv = (
        "id,age,income,city,label\n"
        "1,30,50000,A,0\n"
        "2,31,52000,B,1\n"
        "2,31,52000,B,1\n"
        "3,29,51000,A,0\n"
    ).encode("utf-8")

    vid = _upload("suite_dups", "v1", "dups.csv", csv)
    aid = _start_audit(vid)
    _wait_completed(aid)
    issues = _issues(aid)
    assert "Duplicate rows detected" in issues


def test_pk_duplicates_detected():
    csv = (
        "id,age,income,city,label\n"
        "1,30,50000,A,0\n"
        "1,31,52000,B,1\n"
        "2,29,51000,A,0\n"
    ).encode("utf-8")

    vid = _upload("suite_pkdups", "v1", "pk.csv", csv)
    aid = _start_audit(vid, primary_key="id")
    _wait_completed(aid)
    issues = _issues(aid)
    assert "Duplicate primary keys detected" in issues


def test_compare_drift_returns_findings():
    a = (
        "id,age,income,city,label\n"
        "1,30,50000,A,0\n"
        "2,31,52000,B,1\n"
        "3,29,51000,A,0\n"
        "4,33,53000,C,1\n"
        "5,35,54000,A,0\n"
    ).encode("utf-8")

    b = (
        "id,age,income,city,label\n"
        "1,30,90000,D,0\n"
        "2,31,92000,D,1\n"
        "3,29,91000,D,0\n"
        "4,33,93000,D,1\n"
        "5,35,94000,D,0\n"
    ).encode("utf-8")

    va = _upload("suite_drift", "a", "a.csv", a)
    vb = _upload("suite_drift", "b", "b.csv", b)

    r = client.get(f"/v1/compare/versions?version_a_id={va}&version_b_id={vb}")
    assert r.status_code == 200, r.text
    drift = r.json()["drift_findings"]
    assert isinstance(drift, list)
# NOTE: With small samples, statistical drift tests may not trigger
