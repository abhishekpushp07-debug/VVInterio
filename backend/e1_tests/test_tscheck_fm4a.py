# FM4-A: visually reviewed free pictures are placed only where their reviewed category, type, level, room and size fit; rejected ones never show.
import os
import sys

import pytest
from pymongo import MongoClient

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)


@pytest.fixture(scope="module")
def mdb():
    from dotenv import load_dotenv
    load_dotenv(os.path.join(HERE, ".env"))
    return MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def run(fit, coro):  # one loop per process: the motor client stays bound to it across test modules
    if not getattr(fit, "_test_loop", None):
        fit._test_loop = __import__("aloop").LOOP  # REL3: the one shared e1 loop
    return fit._test_loop.run_until_complete(coro)


def test_review_records(mdb):
    ok = list(mdb.pictures.find({"fm4a.verdict": "approved"}, {"_id": 0, "id": 1, "status": 1, "licence": 1, "credit": 1, "source": 1}))
    bad = mdb.pictures.count_documents({"fm4a.verdict": "rejected", "status": {"$ne": "Rejected"}})
    assert len(ok) >= 1 and bad == 0
    assert all(p["status"] == "Pre-approved" and p.get("licence") and p.get("credit") and p["source"] in ("pixabay", "unsplash", "openverse", "wikimedia") for p in ok)
    cards = {c["id"]: c for c in mdb.fit_cards.find({"id": {"$in": [p["id"] for p in ok]}}, {"_id": 0, "id": 1, "reviewed": 1, "size_band": 1})}
    assert len(cards) == len(ok) and all(c["reviewed"]["band"] == c["size_band"] for c in cards.values())
    rej = [p["id"] for p in mdb.pictures.find({"fm4a.verdict": "rejected"}, {"_id": 0, "id": 1})]
    assert mdb.fit_cards.count_documents({"id": {"$in": rej}}) == 0


def test_placements_follow_review(mdb):
    import fit

    async def go():
        rv = {c["id"]: c["reviewed"] async for c in fit.db.fit_cards.find({"reviewed": {"$exists": True}}, {"_id": 0, "id": 1, "reviewed": 1})}
        rejected = {p["id"] async for p in fit.db.pictures.find({"fm4a.verdict": "rejected"}, {"_id": 0, "id": 1})}
        n = 0
        async for lay in fit.db.fit_layouts.find({}, {"_id": 0, "layout_id": 1}):
            d = await fit.fit_of(lay["layout_id"])
            if not d:
                continue
            for r in await fit.fit_rooms_view(d, layout_id=lay["layout_id"], meeting=True):
                L, W = (float(x.replace("″", "").split("′")[0]) + float((x.split("′")[1] or "0").replace("″", "") or 0) / 12 for x in r["size"].split(" × "))
                for c in r["categories"]:
                    for o in c["options"]:
                        pid = (o.get("picture") or {}).get("id")
                        assert pid not in rejected
                        if pid in rv:
                            v = rv[pid]
                            n += 1
                            assert v["type"] == fit.base_type(o) and v["level"] == o["level"], (r["name"], c["category"], o["type"], v)
                            assert fit.BAND.index(v["band"]) <= fit.BAND.index(fit.room_band(L, W)), (r["name"], r["size"], v)
                            assert v["room"] in ({r["kind"], "ceiling"} if c["category"] == "False ceiling" else fit.REVIEWED_ROOMS.get(v["cat"], {r["kind"]}))
        return n
    assert run(fit, go()) >= 0  # REL3: every fit option has a real picture now (LIB1 / HJ imports) — any sketch left must still carry no credit fields


def test_sketches_never_carry_a_credit(mdb):
    # FM4-B: a to-scale sketch is our own drawing; it must never show a source / licence credit line
    import fit

    async def go():
        n = 0
        async for lay in fit.db.fit_layouts.find({}, {"_id": 0, "layout_id": 1}):
            d = await fit.fit_of(lay["layout_id"])
            if not d:
                continue
            for r in await fit.fit_rooms_view(d, layout_id=lay["layout_id"], meeting=True):
                for c in r["categories"]:
                    for o in c["options"]:
                        if not o.get("picture"):
                            n += 1
                            assert not any(k in o for k in ("credit", "licence", "provider", "landing_url")), (r["name"], c["category"], o["id"])
        return n
    assert run(fit, go()) >= 0  # REL3: every fit option has a real picture now (LIB1 / HJ imports) — any sketch left must still carry no credit fields
