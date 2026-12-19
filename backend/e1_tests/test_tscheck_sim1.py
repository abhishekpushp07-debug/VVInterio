# SIM1 simple add — society/towers, flat+floor, copy/shared edit, tower inheritance+hide, delete/undo/family refusal, existing data, roles
import random
import time

from conftest import png_bytes

ROOMS = [{"tab": "living_dining", "name": "Living + Dining", "L": 15 + 8 / 12, "W": 12.5},
         {"tab": "kitchen", "name": "Kitchen", "L": 10, "W": 8},
         {"tab": "master", "name": "Master bedroom", "L": 14, "W": 12},
         {"tab": "bedroom", "name": "Bedroom 2", "L": 12, "W": 11},
         {"tab": "bedroom", "name": "Bedroom 3", "L": 11, "W": 10},
         {"tab": "pooja", "name": "Pooja", "L": 5, "W": 4}]


def _society(owner, suffix):
    r = owner.post("/sim/societies", json={"name": f"tscheck-sim1-{suffix}", "city": "Pune"})
    assert r.status_code == 200, r.text
    sid = r.json()["id"]
    r = owner.post(f"/sim/societies/{sid}/towers", json={"names": "T1–T6"})
    assert r.status_code == 200 and r.json()["added"] == [f"T{i}" for i in range(1, 7)], r.text
    r2 = owner.post(f"/sim/societies/{sid}/towers", json={"names": "T6-T7"})
    assert r2.json()["skipped"] == ["T6"] and r2.json()["added"] == ["T7"], r2.text
    towers = {t["code"]: t["id"] for t in owner.get(f"/sim/societies/{sid}").json()["towers"]}
    return sid, towers


def test_society_towers_flat_copy_shared_inherit(owner, suffix):
    sid, towers = _society(owner, suffix)
    t1 = towers["T1"]
    r = owner.post(f"/sim/towers/{t1}/flats", json={"code": "303", "rooms": ROOMS})
    assert r.status_code == 200, r.text
    f303 = r.json()["id"]
    f = owner.get(f"/sim/flats/{f303}").json()
    assert f["floor"] == 3 and [x["name"] for x in f["rooms"]][3:5] == ["Bedroom 2", "Bedroom 3"]
    t0 = time.time()
    while not f["ready"] and time.time() - t0 < 30:
        time.sleep(2); f = owner.get(f"/sim/flats/{f303}").json()
    assert f["ready"], "not ready in 30s"
    # copy
    t0 = time.time()
    r = owner.post(f"/sim/flats/{f303}/copy", json={"codes": "403, 503–1503 step 100, 303"})
    assert r.status_code == 200 and time.time() - t0 < 30, r.text
    assert r.json()["created"] == ["403"] + [str(n) for n in range(503, 1504, 100)] and r.json()["skipped"] == ["303"]
    flats = {x["code"]: x["id"] for x in owner.get(f"/sim/towers/{t1}").json()["flats"]}
    # shared edit -> asks, then only
    rooms = [dict(x) for x in ROOMS]; rooms[3]["L"] = 13
    r = owner.put(f"/sim/flats/{flats['503']}", json={"code": "503", "rooms": rooms})
    assert r.json().get("confirm") and r.json()["count"] == 13, r.text
    r = owner.put(f"/sim/flats/{flats['503']}", json={"code": "503", "rooms": rooms, "scope": "only"})
    assert r.json().get("ok"), r.text
    assert [x["L"] for x in owner.get(f"/sim/flats/{flats['503']}").json()["rooms"]][3] == 13
    assert [x["L"] for x in owner.get(f"/sim/flats/{flats['603']}").json()["rooms"]][3] == 12
    # tower plan inherited, hide only on 303
    r = owner.post("/plans", data={"kind": "2d", "tower_id": t1}, files={"file": ("tscheck-plan.png", png_bytes(seed=suffix), "image/png")})
    assert r.status_code == 200, r.text
    key = [u for u in owner.get(f"/sim/towers/{t1}").json()["uploads"] if u["media"] == "plan"][0]["key"]
    inh = [x for x in owner.get(f"/sim/flats/{f303}").json()["inherited"] if x["key"] == key]
    assert inh and inh[0]["from"] == "Tower T1"
    assert owner.post(f"/sim/flats/{f303}/hide", json={"key": key, "hidden": True}).status_code == 200
    assert [x for x in owner.get(f"/sim/flats/{f303}").json()["inherited"] if x["key"] == key][0]["hidden"] is True
    assert [x for x in owner.get(f"/sim/flats/{flats['403']}").json()["inherited"] if x["key"] == key][0]["hidden"] is False


def test_delete_undo_and_family_refusal(owner, consultant, suffix):
    sid, towers = _society(owner, suffix)
    t1 = towers["T1"]
    a = owner.post(f"/sim/towers/{t1}/flats", json={"code": "101", "rooms": ROOMS[:2]}).json()["id"]
    b = owner.post(f"/sim/towers/{t1}/flats", json={"code": "102", "rooms": ROOMS[:2]}).json()["id"]
    r = owner.post(f"/trash/delete/flat/{a}")
    assert r.status_code == 200, r.text
    assert owner.get(f"/sim/flats/{a}").status_code == 404
    assert owner.post(f"/trash/restore/{r.json()['trash_id']}").status_code == 200
    assert owner.get(f"/sim/flats/{a}").status_code == 200
    fam_name = f"tscheck-sim1fam-{suffix}"
    m = "9" + "".join(random.SystemRandom().choice("0123456789") for _ in range(9))
    fr = consultant.post("/families", json={"name": fam_name, "mobile": m, "unit_id": b})
    assert fr.status_code in (200, 201), fr.text
    r = owner.post(f"/trash/delete/flat/{b}")
    assert r.status_code == 409 and fam_name in r.text, f"{r.status_code} {r.text[:300]}"


def test_existing_societies_and_roles(owner, designer, consultant):
    names = [s["name"] for s in owner.get("/sim/societies").json()["societies"]]
    for n in ("Green Meadows", "Aranya", "VV Proof"):
        assert any(n.lower() in x.lower() for x in names), (n, names[:20])
    assert designer.get("/sim/societies").status_code == 200
    assert consultant.get("/sim/societies").status_code == 403
