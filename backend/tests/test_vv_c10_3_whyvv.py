"""Cycle 10.3 · Why VV blocks (F-63): seeded 'Edit me', Owner-only edit, public shows only real text."""
import sys

sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import pytest
import requests
from smoke_api import call, login
from p7_fixture import db
SERIAL = "c10_3"  # REL3: shares the C10.3 family / pitch settings with other modules (conftest.serial_shared_state)

LOCAL = "http://localhost:8001/api"


@pytest.fixture(scope="module")
def tok():
    snap = db.why_vv.find_one({"id": "default"}, {"_id": 0})
    yield {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant")}
    db.why_vv.delete_many({}) if snap is None else db.why_vv.replace_one({"id": "default"}, snap)


def test_seed_is_placeholder_and_public_hides_it(tok):
    db.why_vv.delete_many({})
    d = call("GET", "/why-vv", token=tok["consultant"])[1]
    assert [b["key"] for b in d["blocks"]] == ["materials", "hardware", "warranty", "process", "factory", "sample_kit"]
    assert all("Edit me" in b["body"] and not b["edited"] for b in d["blocks"])
    assert not any(ch.isdigit() for b in d["blocks"] for ch in b["body"])
    assert requests.get(f"{LOCAL}/public/why-vv", timeout=30).json() == {"blocks": [], "comparison": []}


def test_owner_edit_publishes_only_real_blocks(tok):
    d = call("GET", "/why-vv", token=tok["owner"])[1]
    blocks = [{k: b[k] for k in ("key", "title", "body", "items")} for b in d["blocks"]]
    blocks[0]["body"], blocks[0]["items"] = "TEST We use moisture-resistant boards in kitchens.", ["TEST board", " "]
    body = {"blocks": blocks, "comparison": [{"aspect": "TEST Finish", "factory": "Machine-pressed edges", "local": "Hand-applied edges"}]}
    assert call("PUT", "/why-vv", body, tok["consultant"])[0] == 403
    assert call("PUT", "/why-vv", {**body, "blocks": blocks[:3]}, tok["owner"])[0] == 400
    s, out = call("PUT", "/why-vv", body, tok["owner"])
    assert s == 200 and out["blocks"][0]["edited"] and not out["blocks"][1]["edited"] and out["blocks"][0]["items"] == ["TEST board"]
    pub = requests.get(f"{LOCAL}/public/why-vv", timeout=30).json()
    assert [b["key"] for b in pub["blocks"]] == ["materials"] and pub["comparison"][0]["factory"] == "Machine-pressed edges"
    body["comparison"][0]["local"] = "Edit me"
    call("PUT", "/why-vv", body, tok["owner"])
    assert requests.get(f"{LOCAL}/public/why-vv", timeout=30).json()["comparison"] == []


def test_half_filled_comparison_row_stays_private(tok):
    d = call("GET", "/why-vv", token=tok["owner"])[1]
    blocks = [{k: b[k] for k in ("key", "title", "body", "items")} for b in d["blocks"]]
    call("PUT", "/why-vv", {"blocks": blocks, "comparison": [{"aspect": "TEST Finish", "factory": "", "local": ""}]}, tok["owner"])
    assert requests.get(f"{LOCAL}/public/why-vv", timeout=30).json()["comparison"] == []
