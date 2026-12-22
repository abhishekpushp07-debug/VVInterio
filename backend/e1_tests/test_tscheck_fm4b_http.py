# FM4-B HTTP checks: new categories carry reviewed pictures w/ credit, fit truth, coverage, paid-off + spend.
import json
import re

import pytest
from pymongo import MongoClient

FAM = "64591245f038"  # OWNER-3BHK family (own-* options)
REP = "/app/test_reports/fm4b"


@pytest.fixture(scope="module")
def mdb():
    from dotenv import dotenv_values
    e = dotenv_values("/app/backend/.env")
    return MongoClient(e["MONGO_URL"])[e["DB_NAME"]]


def feet(s):
    m = re.match(r"(\d+)′(?:(\d+)″)?", s.strip())
    return int(m.group(1)) + int(m.group(2) or 0) / 12


def _fit(owner):
    r = owner.get(f"/families/{FAM}/fit")
    assert r.status_code == 200, r.text
    return r.json()["rooms"]


def test_new_categories_have_credited_pictures(owner):
    seen = {}
    for r in _fit(owner):
        for c in r["categories"]:
            if c["category"] in ("Sofa", "Dining", "Study"):
                for o in c["options"]:
                    p = o.get("picture")
                    if p and p.get("source") != "vv":
                        assert p.get("credit", {}).get("text", "").startswith(("Image by", "Photo by")), p
                        assert p.get("licence", {}).get("label"), p
                        seen[c["category"]] = seen.get(c["category"], 0) + 1
    assert all(seen.get(k) for k in ("Sofa", "Dining", "Study")), seen


def test_fit_truth_no_rejected_and_size(owner, mdb):
    placed = 0
    for r in _fit(owner):
        small = min(feet(x) for x in r["size"].split(" × ")) < 9
        for c in r["categories"]:
            for o in c["options"]:
                pid = (o.get("picture") or {}).get("id")
                if not pid:
                    continue
                placed += 1
                d = mdb.pictures.find_one({"id": pid}, {"fm4a": 1, "status": 1}) or {}
                assert (d.get("fm4a") or {}).get("verdict") != "rejected" and d.get("status") != "Rejected", (pid, d)
                if small:
                    assert (d.get("fm4a") or {}).get("band") != "L", (r["name"], pid, d)
                    assert not re.search(r"\b(queen|king|l-shape|6-seater|8-seater)\b", (o["type"] + " " + o["spec"]).lower()), (r["name"], o["type"])
    assert placed > 0


def test_coverage_new_rows(owner):
    after = json.load(open(f"{REP}/coverage_after.json"))
    for cat in ("Sofa", "Dining", "Study", "Pooja"):
        assert cat in after["per_category"]
    exp = {x["id"]: x for x in after["per_flat_type"]}
    lays = [x for x in owner.get("/fm2br/layouts").json()["layouts"] if x["id"] in exp][:4]
    assert lays
    for l in lays:
        r = owner.get(f"/fm2br/coverage/{l['id']}")
        assert r.status_code == 200
        cats = {x["category"] for x in r.json()["rows"]}
        assert {"Sofa", "Dining", "Study", "Pooja"} <= cats, cats
        assert r.json()["totals"]["pictures"] == exp[l["id"]]["pictures"]


def test_paid_off_and_spend(owner, mdb):
    n0, c0 = mdb.ai_calls.count_documents({"mock": {"$ne": True}}), round(sum(x.get("cost_inr") or 0 for x in mdb.ai_calls.find({}, {"cost_inr": 1})), 2)
    r1 = owner.post("/fm2b/options/own-living-sofa-1/regenerate")
    assert r1.status_code == 423 and "Auto-fill pictures is off" in r1.text, r1.text
    lid = owner.get(f"/families/{FAM}/fit").json().get("made_for_flat") or "x"
    r2 = owner.post(f"/fm2b/layouts/{lid}/generate-missing")
    assert r2.status_code in (423, 404), r2.text
    cost = round(sum(x.get("cost_inr") or 0 for x in mdb.ai_calls.find({}, {"cost_inr": 1})), 2)
    assert mdb.ai_calls.count_documents({"mock": {"$ne": True}}) == n0 and cost == c0, (n0, cost)  # TST1: rule — the refused calls spend nothing
