# FM2b hard-off: with Auto-fill OFF, regenerate / generate-missing refuse with 423 and queue no job. Never toggles the switch.
import pytest
from conftest import client_for
from fm2_lock import fm2_serial  # noqa: F401,E402  (autouse: FM2 suites run one at a time across xdist workers)

OWNER = "owner@vvinteriors.in"


def test_fm2b_refuses_when_off(owner):
    c = owner
    s = c.get("/fm2b/settings")
    assert s.status_code == 200, s.text
    if s.json().get("auto_fill"):
        pytest.skip("Auto-fill is ON — not touching it")
    jobs = c.get("/fm2b/jobs").json()["jobs"]
    assert jobs, "need an existing job row to get real option/layout ids"
    oid, lid = jobs[0]["oid"], jobs[0].get("layout_id")
    before = len(jobs)
    r = c.post(f"/fm2b/options/{oid}/regenerate")
    assert r.status_code == 423 and "Auto-fill pictures is off" in r.text, r.text
    if lid:
        r2 = c.post(f"/fm2b/layouts/{lid}/generate-missing")
        assert r2.status_code == 423 and "Auto-fill pictures is off" in r2.text, r2.text
    after = c.get("/fm2b/jobs").json()["jobs"]
    assert len(after) == before
    assert after[0]["created_at"] == jobs[0]["created_at"]
