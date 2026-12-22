# FM4-A HTTP checks: fit truth, coverage, credits, paid-off + spend.
import json
import os
import re

import pytest
from pymongo import MongoClient

FAMS = ["64591245f038", "5e1f9f58459d"]
REP = "/app/test_reports/fm4a"


@pytest.fixture(scope="module")
def mdb():
    from dotenv import dotenv_values
    e = dotenv_values("/app/backend/.env")
    return MongoClient(e["MONGO_URL"])[e["DB_NAME"]]


def feet(s):
    m = re.match(r"(\d+)′(?:(\d+)″)?", s.strip())
    return int(m.group(1)) + int(m.group(2) or 0) / 12


def test_fit_no_rejected_and_size(owner):
    rejected = {v["id"] for v in json.load(open(f"{REP}/verdicts_all.json")) if v["verdict"] == "rejected"}
    d = owner.get("/families/64591245f038/fit")
    assert d.status_code == 200
    rooms = d.json()["rooms"]
    placed = 0
    for r in rooms:
        for c in r["categories"]:
            for o in c["options"]:
                pid = (o.get("picture") or {}).get("id")
                if pid:
                    placed += 1
                    assert pid not in rejected, (r["name"], o["id"], pid)
        if r["kind"] == "bedroom" or "Bed" in r["name"]:
            a, b = (feet(x) for x in r["size"].split(" × "))
            if min(a, b) < 9:
                for c in r["categories"]:
                    if c["category"] == "Beds":
                        for o in c["options"]:
                            assert not re.search(r"queen|king", (o["type"] + " " + o["spec"]).lower()), (r["name"], o["type"])
    assert placed > 0


def test_coverage_matches_after(owner):
    after = json.load(open("/app/test_reports/qa1/coverage_now.json"))  # latest snapshot (QA1 m8: size checks use the group's smallest room)
    for cat in ("False ceiling", "Crockery / bar"):
        assert after["per_category"][cat]["pictures"] > 50
    lays = owner.get("/fm2br/layouts").json()["layouts"]
    exp = {x["id"]: x for x in after["per_flat_type"]}
    checked = 0
    for l in lays[:6]:
        r = owner.get(f"/fm2br/coverage/{l['id']}")
        assert r.status_code == 200, r.text
        tot = r.json()["totals"]
        if l["id"] in exp:
            assert tot["pictures"] == exp[l["id"]]["pictures"], (l, tot, exp[l["id"]])
            checked += 1
    assert checked > 0


def test_credits_on_approved(owner):
    approved = {v["id"] for v in json.load(open(f"{REP}/verdicts_all.json")) if v["verdict"] == "approved"}
    d = owner.get("/families/64591245f038/fit").json()
    seen = 0
    for r in d["rooms"]:
        for c in r["categories"]:
            for o in c["options"]:
                p = o.get("picture") or {}
                if p.get("id") in approved:
                    seen += 1
                    assert p.get("source") and p.get("licence", {}).get("label") and p.get("credit", {}).get("text"), p
    assert seen > 0


def _spend(mdb):
    return mdb.ai_calls.count_documents({"mock": {"$ne": True}}), round(sum(x.get("cost_inr") or 0 for x in mdb.ai_calls.find({}, {"cost_inr": 1})), 2)


def test_paid_off_and_spend(owner, mdb):
    before = _spend(mdb)
    r1 = owner.post("/fm2b/options/own-bed-small-beds-1/regenerate")
    assert r1.status_code == 423 and "Auto-fill pictures is off" in r1.text
    lid = owner.get("/families/64591245f038/fit").json().get("made_for_flat") or ""
    r2 = owner.post(f"/fm2b/layouts/{lid or 'x'}/generate-missing")
    assert r2.status_code in (423, 404), r2.text
    assert _spend(mdb) == before  # refused paid calls add no ai_calls row and no spend (relative: other suites may log free test-hook rows)
