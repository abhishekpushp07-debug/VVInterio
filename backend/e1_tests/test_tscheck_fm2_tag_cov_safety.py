"""FM2 JRN-619/620 — tag fix changes matching; coverage per flat type + project; frozen PDFs identical; no prices in meeting; FIT1 intact."""
import hashlib
import json
import re
from fm2_helpers import DB, OWNER_L, P101_FAM, meet, ai_calls
from fm2_lock import fm2_serial  # noqa: F401,E402  (autouse: FM2 suites run one at a time across xdist workers)


def test_coverage(owner):
    r = owner.get("/fm2/coverage", timeout=120)
    assert r.status_code == 200, r.text
    ft = next(x for x in r.json()["flat_types"] if x["layout_id"] == OWNER_L)
    assert ft["options"] == 130 and ft["with_picture"] >= 52 and ft["pct"] >= 40, ft  # FM2 curation round (Owner-reviewed): 21.5% → 40.8%
    assert r.json()["projects"] and all("pct" in p for p in r.json()["projects"])


def test_tag_fix_changes_matching(owner):
    """Find a card filling a False-ceiling option of a fresh tscheck layout, retag it slat wall, rebuild: it stops filling ceiling."""
    import uuid
    sfx = uuid.uuid4().hex[:6]
    r = owner.post("/flat-type-library", json={"code": f"TSCHK-TAG{sfx}", "name": f"tscheck-fm2tag-{sfx}", "bhk": "1 BHK", "carpet_sqft": 500,
                                               "rooms": [{"name": "Living", "area_type": "living", "L": 16, "W": 12}]})
    assert r.status_code == 200, r.text
    lid = r.json()["id"]
    st = owner.get(f"/fit/layouts/{lid}").json()
    ceil = next(c for c in st["rooms"][0]["categories"] if "ceiling" in c["category"].lower())
    filled = [o for o in ceil["options"] if o["picture"] and o["source"] == "database"]
    assert filled, "no library picture fills a ceiling option"
    pid = filled[0]["picture"]["id"]
    oid = filled[0]["id"]
    orig = DB.fit_cards.find_one({"id": pid}, {"_id": 0})
    assert orig, pid
    try:
        t = owner.post(f"/fm2/cards/{pid}/tag", json={"field": "ceiling_type", "value": "slat wall"})
        assert t.status_code == 200, t.text
        owner.post(f"/fit/layouts/{lid}/rebuild", timeout=180)
        import time
        for _ in range(20):
            st = owner.get(f"/fit/layouts/{lid}").json()
            ceil = next(c for c in st["rooms"][0]["categories"] if "ceiling" in c["category"].lower())
            if all((o["picture"] or {}).get("id") != pid for o in ceil["options"]):
                break
            time.sleep(1)
        assert all((o["picture"] or {}).get("id") != pid for o in ceil["options"]), f"{pid} still fills ceiling option {oid}"
    finally:
        DB.fit_cards.replace_one({"id": pid}, orig)
        owner.post(f"/trash/delete/flat_type/{lid}")  # QA1 (isolation): tests/test_fm2_retest checks no tscheck-fm2 layout is left behind


def test_safety_no_prices_fit1_frozen(owner):
    n_ai = ai_calls()
    for t in ("minimal", "modern", "royal"):
        d = meet(owner, t)
        assert d["mode"] == "fit" and d["has_sizes"] is True and len(d["made_for_flat"]) >= 3
        s = json.dumps(d, ensure_ascii=False)
        assert "₹" not in s and not re.search(r'"(price|rate|amount|mrp|cost)"\s*:', s), t
    fid = "a0780b1361d8"
    rv = owner.get(f"/families/{fid}/review").json()
    assert rv["versions"]
    for v in rv["versions"]:
        data = owner.get(f"/families/{fid}/selections/{v['ref']}/pdf").content
        assert hashlib.sha256(data).hexdigest() == v["pdf_hash"], v["ref"]
    assert ai_calls() == n_ai
