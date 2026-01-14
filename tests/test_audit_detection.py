import time
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_audit_detects_expected_issues(tmp_path):
    # Create a small synthetic CSV inline
    csv = (
        "id,age,income,city,label,label_copy\n"
        "1,30,50000,A,0,0\n"
        "2,31,,A,0,0\n"
        "3,32,999999,A,1,1\n"
        "3,32,999999,A,1,1\n"
    ).encode("utf-8")

    r = client.post(
        "/v1/datasets/upload?name=test_ds&version_tag=v1",
        files={"file": ("test.csv", csv, "text/csv")},
    )
    assert r.status_code == 200
    version_id = r.json()["version"]["id"]

    r2 = client.post(
        f"/v1/audits/start/{version_id}",
        json={"label_column": "label", "primary_key": "id"},
    )
    assert r2.status_code == 200
    audit_id = r2.json()["audit_id"]

    # Poll status briefly (BackgroundTasks executes in-process in tests)
    for _ in range(20):
        s = client.get(f"/v1/audits/{audit_id}/status").json()
        if s["status"] == "COMPLETED":
            break
        time.sleep(0.1)

    findings = client.get(f"/v1/audits/{audit_id}/findings").json()["items"]
    issue_names = {f["issue_name"] for f in findings}

    # Expect at least these
    assert "High missingness in columns" in issue_names or "Duplicate rows detected" in issue_names
    assert "Duplicate rows detected" in issue_names
    assert "Duplicate primary keys detected" in issue_names
