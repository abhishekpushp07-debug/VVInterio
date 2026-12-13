import sys
sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import subprocess
import pytest
from smoke_api import call, login
from p7_fixture import db


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant", "designer")}


def eligible(aid):
    code = ("import asyncio,sys; sys.path.insert(0,'/app/backend')\nfrom dotenv import load_dotenv; load_dotenv('/app/backend/.env')\nimport rights\n"
            f"print(asyncio.run(rights.public_eligible('{aid}')))")
    return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60).stdout.strip() == "True"


def test_x1022_rights_owner_only_and_filters(tok):
    assert call("GET", "/rights/images", token=tok["consultant"])[0] == 403
    assert call("GET", "/rights/images", token=tok["designer"])[0] == 403
    s, r = call("GET", "/rights/images?family=sofas&theme=modern&page_size=10", token=tok["owner"])
    assert s == 200 and r["total"] > 0 and all(x["family"] for x in r["items"]) and all("modern" in x["themes"] for x in r["items"])
    assert all(x["source"] in ("wholeflat", "ceiling", "upload") for x in r["items"])
    assert call("GET", "/rights/images?audience=Everyone", token=tok["owner"])[0] == 400


def test_jrn341_mark_three_public_with_confirmation_and_audit(tok):
    r = call("GET", "/rights/images?family=sofas&audience=Private&page_size=6", token=tok["owner"])[1]
    ids = list(dict.fromkeys(x["asset_id"] for x in r["items"]))[:3]
    keep = db.assets.find_one({"id": r["items"][-1]["asset_id"]}, {"audience": 1})
    try:
        assert call("POST", "/rights/bulk", {"audience": "Public", "asset_ids": ids, "confirm_count": 3}, token=tok["consultant"])[0] == 403
        s, p = call("POST", "/rights/bulk", {"audience": "Public", "asset_ids": ids, "preview": True}, token=tok["owner"])
        assert s == 200 and p["would_change"] == 3
        s, e = call("POST", "/rights/bulk", {"audience": "Public", "asset_ids": ids, "confirm_count": 5}, token=tok["owner"])
        assert s == 409 and all(db.assets.find_one({"id": i})["audience"] != "Public" for i in ids)
        s, b = call("POST", "/rights/bulk", {"audience": "Public", "asset_ids": ids, "confirm_count": 3}, token=tok["owner"])
        assert s == 200 and b["changed"] == 3
        assert all(db.assets.find_one({"id": i})["audience"] == "Public" for i in ids)
        assert db.rights_audit.count_documents({"batch": b["batch"], "to": "Public"}) == 3
        assert all(eligible(i) for i in ids[:1])
        if keep["_id"] and r["items"][-1]["asset_id"] not in ids:
            assert db.assets.find_one({"_id": keep["_id"]})["audience"] == keep["audience"]
        rows = call("GET", "/rights/audit?limit=5", token=tok["owner"])[1]["rows"]
        assert {x["asset_id"] for x in rows[:3]} == set(ids)
        ed = db.assets.find_one({"source": "editorial"}, {"id": 1})["id"]
        assert call("POST", "/rights/bulk", {"audience": "Public", "asset_ids": [ed], "confirm_count": 1}, token=tok["owner"])[0] == 400
    finally:
        s, b2 = call("POST", "/rights/bulk", {"audience": "Private", "asset_ids": ids, "confirm_count": 3}, token=tok["owner"])
        assert s == 200 and db.rights_audit.count_documents({"batch": b2["batch"], "to": "Private"}) == 3
        assert not eligible(ids[0])


def test_ai_images_public_eligible_by_rule():
    b = db.boards.find_one({"type": "editorial", "images.approved": True}, {"images": 1})
    assert eligible(next(i["asset_id"] for i in b["images"] if i.get("approved")))
    c = db.concepts.find_one({"status": "approved"}, {"images": 1})
    assert eligible(c["images"][0]["asset_id"])
    r = db.concepts.find_one({"status": "rejected"}, {"images": 1})
    assert r is None or not eligible(r["images"][0]["asset_id"])
