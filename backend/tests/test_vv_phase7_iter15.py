"""Cycle 7 (iteration 15) retest of iteration-14 fixes: board undo/flat guards, board codes, stale classify jobs, bands counts, alternatives tones, review pictures."""
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests")
import pytest
from smoke_api import call, login
from p7_fixture import db, fixture, op

SFX = str(int(time.time()) % 100000).zfill(5)
ROLES = [{"hex": h} for h in ("#F2EDE4", "#C9B79C", "#8A6E4B", "#E8E1D5", "#2F4F4F")]


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant", "designer", "estimator")}


@pytest.fixture(scope="module")
def fam(tok):
    f = fixture(tok["consultant"], "TEST P7 It15", "92" + SFX + "715")
    yield f
    db.projects.delete_one({"id": f["id"]})


@pytest.fixture(scope="module")
def made_boards():
    codes = []
    yield codes
    for c in codes:
        db.boards.delete_one({"code": c})


def rooms(tok, fid):
    return {r["room_id"]: r for r in call("GET", f"/families/{fid}/moodboards", token=tok)[1]["rooms"]}


def state(tok, fid):
    return {r: (x["state"], x["board"] and x["board"]["code"]) for r, x in rooms(tok, fid).items()}


def codes(tok, n=8):
    return [b["code"] for b in call("GET", "/moodboards", token=tok)[1]["boards"][:n]]


def patch(tok, fid, body):
    v = call("GET", f"/families/{fid}/customise", token=tok)[1]["version"]
    return call("PATCH", f"/families/{fid}/selection", {"version": v, **body}, tok)


# Board undo: A,B,C -> B -> A -> Inherited
def test_three_step_undo_to_inherited(tok, fam):
    t, fid = tok["consultant"], fam["id"]
    rid = next(r for r in rooms(t, fid) if r != fam["living"])
    anc = call("GET", f"/families/{fid}/moodboards", token=t)[1]["anchor"]
    a, b, c = [x for x in codes(t) if x != anc][:3]
    assert rooms(t, fid)[rid]["state"] == "Inherited"
    for code in (a, b, c):
        op(t, fid, {"op": "board_room", "room_id": rid, "value": code})
    for exp in (b, a):
        op(t, fid, {"op": "board_undo"})
        st = rooms(t, fid)[rid]
        assert st["state"] == "Custom" and st["board"]["code"] == exp
    op(t, fid, {"op": "board_undo"})
    st = rooms(t, fid)[rid]
    assert st["state"] == "Inherited" and st["board"]["code"] == anc
    s, r = patch(t, fid, {"op": "board_undo"})
    assert s == 400 and "Nothing to undo" in str(r)


# Whole flat undo restores mixed per-room boards in ONE step
def test_flat_undo_restores_mixed_rooms(tok, fam):
    t, fid = tok["consultant"], fam["id"]
    rids = list(rooms(t, fid))
    cs = codes(t)
    op(t, fid, {"op": "board_room", "room_id": rids[0], "value": cs[4]})
    op(t, fid, {"op": "board_room", "room_id": rids[1], "value": cs[5]})
    before = state(t, fid)
    op(t, fid, {"op": "board_flat", "value": cs[6]})
    assert all(v == ("Inherited", cs[6]) for v in state(t, fid).values())
    op(t, fid, {"op": "board_undo"})
    assert state(t, fid) == before
    op(t, fid, {"op": "board_undo"})  # undoes rids[1] assignment
    after = state(t, fid)
    assert after[rids[1]] != ("Custom", cs[5]) and after[rids[0]] == ("Custom", cs[4])


# Board codes max+1 (no duplicate after delete); hidden board rejected by board_flat
def test_board_codes_and_hidden_flat(tok, fam, made_boards):
    d, t = tok["designer"], tok["consultant"]
    mk = lambda n: call("POST", "/moodboards", {"name": f"TEST_It15 {n}", "collection": "Warm neutrals", "roles": ROLES, "approved_levels": ["modern"]}, d)
    s1, x = mk("X")
    assert s1 == 200, x
    made_boards.append(x["code"])
    s2, y = mk("Y")
    assert s2 == 200
    made_boards.append(y["code"])
    db.boards.delete_one({"code": x["code"]})
    s3, z = mk("Z")
    assert s3 == 200
    made_boards.append(z["code"])
    assert z["code"] != y["code"] and int(z["code"][1:]) == int(y["code"][1:]) + 1
    assert db.boards.count_documents({"code": z["code"]}) == 1
    assert call("PATCH", f"/moodboards/{z['code']}", {"hidden": True}, d)[0] == 200
    s, r = patch(t, fam["id"], {"op": "board_flat", "value": z["code"]})
    assert s == 400 and "This board is hidden" in str(r)
    s, r = patch(t, fam["id"], {"op": "board_room", "room_id": fam["living"], "value": z["code"]})
    assert s == 400 and "This board is hidden" in str(r)
    for c in list(made_boards):
        db.boards.delete_one({"code": c})


# board_flat with no in-scope rooms -> 400 (not 500)
def test_board_flat_no_rooms_in_scope(tok):
    t = tok["consultant"]
    f = fixture(t, "TEST P7 It15 Empty", "93" + SFX + "715", swaps=0, extra=False)
    try:
        fl = call("GET", f"/families/{f['id']}", token=t)[1]["flats"][0]
        for r in fl["rooms"]:
            call("PATCH", f"/families/{f['id']}/rooms", {"unit_id": f["unit_id"], "room_id": r["room_id"], "scope": "deferred"}, t)
        assert rooms(t, f["id"]) == {}
        s, r = patch(t, f["id"], {"op": "board_flat", "value": codes(t, 1)[0]})
        assert s == 400 and "No rooms are in scope" in str(r), (s, r)
    finally:
        db.projects.delete_one({"id": f["id"]})


# GET /bands totals exclude retired categories; family display names
def test_bands_totals_and_names(tok):
    s, b = call("GET", "/bands", token=tok["estimator"])
    assert s == 200
    live = db.items.distinct("key", {"status": {"$ne": "draft"}, "category_retired": {"$ne": True}})
    assert b["items_total"] == len(live)
    assert b["unbanded"] == max(0, len(live) - db.item_bands.count_documents({"item_key": {"$in": live}}))
    names = b["family_names"]
    assert isinstance(names, dict) and all(k in names for k in b["bands"])
    assert any(names[k] and names[k] != k for k in b["bands"])


# Stale Running job (>15 min) is timed out so a new classify starts; a fresh one still blocks (409)
@pytest.mark.skipif(__import__("os").environ.get("VV_ALLOW_PAID_TESTS") != "1", reason="PAID live AI call (Universal Key) — set VV_ALLOW_PAID_TESTS=1 to run")
def test_classify_stale_job(tok):
    e = tok["estimator"]
    # wait for any real job to finish
    for _ in range(60):
        if not db.band_jobs.find_one({"status": "Running", "id": {"$not": {"$regex": "^TEST_"}}}):
            break
        time.sleep(2)
    fresh, stale = f"TEST_fresh_{uuid.uuid4().hex[:6]}", f"TEST_stale_{uuid.uuid4().hex[:6]}"
    now = datetime.now(timezone.utc)
    ids = [fresh, stale]
    try:
        db.band_jobs.insert_one({"id": fresh, "total": 1, "done": 0, "failed": 0, "status": "Running", "at": now.isoformat(), "by": "TEST"})
        s, r = call("POST", "/bands/classify", {"limit": 1}, e)
        assert s == 409, (s, r)
        assert db.band_jobs.find_one({"id": fresh})["status"] == "Running"
        db.band_jobs.delete_one({"id": fresh})
        db.band_jobs.insert_one({"id": stale, "total": 1, "done": 0, "failed": 0, "status": "Running", "at": (now - timedelta(minutes=20)).isoformat(), "by": "TEST"})
        s, r = call("POST", "/bands/classify", {"limit": 1}, e)
        assert s == 200, r
        assert db.band_jobs.find_one({"id": stale})["status"] == "Stopped (timed out)"
        for _ in range(45):
            j = call("GET", f"/bands/jobs/{r['id']}", token=e)[1]
            if j["status"] != "Running":
                break
            time.sleep(2)
        assert j["status"] == "Finished" and j["done"] == j["total"], j
    finally:
        db.band_jobs.delete_many({"id": {"$in": ids}})


# Alternatives colour accepts a comma list (any of the tones)
def test_alternatives_comma_colours(tok, fam):
    t, fid = tok["consultant"], fam["id"]
    cz = call("GET", f"/families/{fid}/customise", token=t)[1]
    r = next(r for r in cz["rooms"] if any(not l["retained"] for l in r["lines"]))
    line = next(l for l in r["lines"] if not l["retained"])
    url = f"/families/{fid}/customise/alternatives?room_id={r['room_id']}&slot_id={line['slot_id']}"
    base = call("GET", url, token=t)[1]
    cols = [c for c in base["colours"] if any(c in i["colours"] for i in base["items"])][:2] or base["colours"][:2]
    counts = {}
    for c in cols:
        counts[c] = call("GET", f"{url}&colour={c}", token=t)[1]["count"]
    both = call("GET", f"{url}&colour={','.join(cols)}", token=t)[1]
    assert both["count"] >= max(counts.values())
    assert all(set(cols) & set(i["colours"]) for i in both["items"])


# Review / PDF pictures follow effective items (swaps), not the style cover
def test_review_pictures_follow_effective_items(tok, fam):
    t, fid = tok["consultant"], fam["id"]
    cz = {r["name"]: r for r in call("GET", f"/families/{fid}/customise", token=t)[1]["rooms"]}
    rv = call("GET", f"/families/{fid}/review", token=t)[1]
    swapped_heroes = set()
    for r in rv["rooms"]:
        c = cz[r["room"]]
        heroes = [x for x in dict.fromkeys((l["item"] or {}).get("hero_asset") for l in c["lines"] if not l["retained"]) if x]
        assert r["pictures"] == heroes[:2], r["room"]
        swapped_heroes |= {(l["item"] or {}).get("hero_asset") for l in c["lines"] if (c["room_id"], l["slot_id"], (l["item"] or {}).get("key")) in set(fam["swaps"])}
    allpics = {p for r in rv["rooms"] for p in r["pictures"]}
    print("swapped heroes", swapped_heroes, "in pics", swapped_heroes & allpics)
    assert swapped_heroes, "fixture swaps should be visible in customise"
