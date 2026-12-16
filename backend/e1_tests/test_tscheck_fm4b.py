# FM4-B: pack v5 carries exactly the visually approved FM4-B pictures + their reviewed fit cards; coverage report matches the live endpoint.
import gzip
import json

from bson import json_util

import pictures_pack
import prod_pack

REP = "/app/test_reports/fm4b"


def test_pack_v5_only_approved_fm4b():
    p = pictures_pack.read_pack()
    assert p["version"] == 5 == pictures_pack.VERSION and prod_pack.VERSION >= 5  # the production pack moved on (v6 MB23R, v7 TOUR1, v8 MBR2); pictures pack stays v5
    b = [x for x in p["collections"]["pictures"] if (x.get("fm4a") or {}).get("phase") == "FM4-B"]
    assert len(b) == 233
    assert all(x["fm4a"]["verdict"] == "approved" and x["status"] == "Pre-approved" and x.get("credit") and x.get("licence") for x in b)
    assert not [x for x in p["collections"]["pictures"] if (x.get("fm4a") or {}).get("verdict") == "rejected"]
    assert len(p["collections"]["poster_renders"]) == 325
    cards = {x["id"]: x for x in json_util.loads(gzip.open(prod_pack.PACK, "rt").read())["collections"]["fit_cards"]}
    assert all(x["id"] in cards and cards[x["id"]].get("reviewed") for x in b)


def test_coverage_after_matches_endpoint(owner):
    after = {x["id"]: x for x in json.load(open("/app/test_reports/qa1/coverage_now.json"))["per_flat_type"]}  # QA1 m8 snapshot
    lays = [x for x in owner.get("/fm2br/layouts").json()["layouts"] if x["id"] in after][:5]
    assert lays
    for l in lays:
        assert owner.get(f"/fm2br/coverage/{l['id']}").json()["totals"]["pictures"] == after[l["id"]]["pictures"]
