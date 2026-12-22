# FM2b-R: approved-only free tiers in meetings; Owner coverage; paid generation stays off; spend unchanged.
import os

import pytest
from pymongo import MongoClient
from fm2_lock import fm2_serial  # noqa: F401,E402  (autouse: FM2 suites run one at a time across xdist workers)

pytestmark = pytest.mark.xdist_group("fm2b_settings")
OWNER3 = "34cc6ad467dd"
SIM_LABEL = "Similar look — sized for your room"


@pytest.fixture(scope="module")
def mdb():
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
    return MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def spend(mdb):
    return round(sum(x.get("cost_inr") or 0 for x in mdb.ai_calls.find({}, {"_id": 0, "cost_inr": 1})), 4), mdb.ai_calls.count_documents({"mock": {"$ne": True}})


def options(c, lid=OWNER3):
    r = c.get(f"/fit/layouts/{lid}")
    assert r.status_code == 200, r.text
    return [(rm, cat, o) for rm in r.json()["rooms"] for cat in rm["categories"] for o in cat["options"]]


def run(fit, coro):  # one loop per process: the motor client stays bound to it across test modules
    if not getattr(fit, "_test_loop", None):
        fit._test_loop = __import__("aloop").LOOP  # REL3: the one shared e1 loop
    return fit._test_loop.run_until_complete(coro)


def test_coverage_owner_only(owner, consultant):
    r = owner.get("/fm2br/layouts")
    assert r.status_code == 200 and r.json()["layouts"], r.text
    assert consultant.get("/fm2br/layouts").status_code == 403
    assert consultant.get(f"/fm2br/coverage/{OWNER3}").status_code == 403
    assert consultant.post("/fm2br/approved", json={"on": False}).status_code == 403
    c = owner.get(f"/fm2br/coverage/{OWNER3}").json()
    assert c["rows"] and all(x["gap"] == max(0, x["target"] - x["pictures"]) for x in c["rows"])
    t = {x["category"]: x["target"] for x in c["rows"]}
    for k, v in {"Beds": 15, "Wardrobes": 15, "Sofa": 15, "Study": 10, "Dining": 10, "False ceiling": 10}.items():
        if k in t:
            assert t[k] == v, (k, t[k])


def test_only_approved_items_shown(owner, mdb):
    st = mdb.fm2b_settings.find_one({"id": "main"}, {"_id": 0}) or {}
    assert not st.get("meeting_on") and not st.get("auto_fill"), st
    bad_ai = {x["picture_id"] for x in mdb.fm2b_review.find({"kind": "ai", "verdict": "rejected"})}
    ok_ai = {x["picture_id"] for x in mdb.fm2b_review.find({"kind": "ai", "verdict": "approved"})}
    sim_ok = {}
    for x in mdb.fm2b_review.find({"kind": "similar", "verdict": "approved"}):
        sim_ok.setdefault(x["picture_id"], set()).add(x["option_type"])
    fm2b_ids = {x["id"] for x in mdb.eng0_pictures.find({"fm2b": True}, {"_id": 0, "id": 1})}
    for _, cat, o in options(owner):
        pid = (o.get("picture") or {}).get("id")
        if o.get("source") == "Similar look":
            assert o["label"] == SIM_LABEL, o["label"]
            assert pid in sim_ok and o["type"] in sim_ok[pid], (cat["category"], o["type"], pid)
        elif pid in fm2b_ids:
            assert pid in ok_ai and pid not in bad_ai, (cat["category"], o["type"], pid)


def test_tier_order_in_meetings(mdb):
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import fit

    async def go():
        return await fit.fit_rooms_view(await fit.fit_of(OWNER3), layout_id=OWNER3, meeting=True)
    order = {"database": 0, "VV visualisation": 1, "shared": 2, "Similar look": 3}
    for rm in run(fit, go()):
        for cat in rm["categories"]:
            pic = [o for o in cat["options"] if o.get("picture")]
            sk = [o for o in cat["options"] if not o.get("picture")]
            assert cat["options"][:len(pic)] == pic, (rm["name"], cat["category"])  # sketches last
            assert len(pic) + len(sk) == len(cat["options"])
            ranks = [order.get(o.get("source"), 1) for o in pic]
            assert ranks == sorted(ranks), (rm["name"], cat["category"], [o.get("source") for o in pic])


def test_switch_off_hides_free_tier_extras(owner, mdb):
    try:
        assert owner.post("/fm2br/approved", json={"on": False}).status_code == 200
        off = options(owner)
        fm2b_ids = {x["id"] for x in mdb.eng0_pictures.find({"fm2b": True}, {"_id": 0, "id": 1})}
        assert not [o for _, _, o in off if o.get("source") == "Similar look"]
        assert not [o for _, _, o in off if (o.get("picture") or {}).get("id") in fm2b_ids]
    finally:
        assert owner.post("/fm2br/approved", json={"on": True}).json()["approved_on"] is True


def test_paid_generation_stays_off(owner, mdb):
    before = spend(mdb)
    jobs = owner.get("/fm2b/jobs").json()["jobs"]
    parked = mdb.fm2b_jobs.count_documents({"status": "parked"})
    r = owner.post(f"/fm2b/options/{jobs[0]['oid']}/regenerate")
    assert r.status_code == 423 and "Auto-fill pictures is off" in r.text, r.text
    r = owner.post(f"/fm2b/layouts/{OWNER3}/generate-missing")
    assert r.status_code == 423 and "Auto-fill pictures is off" in r.text, r.text
    owner.get(f"/fm2br/coverage/{OWNER3}")
    assert mdb.fm2b_jobs.count_documents({"status": "parked"}) == parked
    assert spend(mdb) == before
