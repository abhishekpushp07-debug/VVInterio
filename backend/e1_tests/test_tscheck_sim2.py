# SIM2 simple Present: start from flat, family-only size edits, best-fit badges, guest hint, TV privacy, FM2b off
import time
import httpx

from conftest import BASE

ROOMS = [{"tab": "living_dining", "name": "Living and Dining", "L": 16, "W": 12},
         {"tab": "kitchen", "name": "Kitchen", "L": 9, "W": 8},
         {"tab": "master", "name": "Master bedroom", "L": 11, "W": 10},
         {"tab": "bedroom", "name": "Bedroom 2", "L": 8.25, "W": 8 + 11 / 12}]


def _flat(owner, suffix, code="901"):
    r = owner.post("/sim/societies", json={"name": f"tscheck-sim2-{suffix}", "city": "Pune"})
    assert r.status_code == 200, r.text
    sid = r.json()["id"]
    assert owner.post(f"/sim/societies/{sid}/towers", json={"names": "A"}).status_code == 200
    tid = owner.get(f"/sim/societies/{sid}").json()["towers"][0]["id"]
    r = owner.post(f"/sim/towers/{tid}/flats", json={"code": code, "rooms": ROOMS})
    assert r.status_code == 200, r.text
    return tid, r.json()["id"]


def _styles(c, fid, uid):
    d = None
    for _ in range(40):  # up to 2 min: style fit is prepared in the background and is slower while the parallel suite runs
        r = c.get(f"/families/{fid}/indesign", params={"theme": "minimal", "unit_id": uid})
        assert r.status_code == 200, r.text
        d = r.json()
        if d["styles"] and all(s.get("fit") for s in d["styles"]) and not d.get("preparing"):
            return d, r.text
        time.sleep(3)
    raise AssertionError(f"styles never ready: n={len(d['styles'])} preparing={d.get('preparing')}")


def test_present_new_and_choose_family(owner, consultant, suffix):
    tid, u1 = _flat(owner, suffix)
    u2 = owner.post(f"/sim/towers/{tid}/flats", json={"code": "902", "rooms": ROOMS}).json()["id"]
    t0 = time.time()
    r = owner.post("/meetings/start", json={"unit_id": u1, "new_family": True, "name": "", "place": "Home"})
    assert r.status_code == 200 and time.time() - t0 < 6, r.text
    d = r.json()
    assert d["unit_id"] == u1 and d["chapter"] == "welcome"
    r = owner.post("/meetings/start", json={"unit_id": u1, "new_family": True, "name": f"tscheck-sim2-{suffix} Fam", "place": "Home"})
    fam = r.json()["family_id"]
    r = owner.post("/meetings/start", json={"family_id": fam, "unit_id": u2, "place": "Home"})
    assert r.status_code == 200 and r.json()["unit_id"] == u2, r.text
    flats = {x["unit_id"] for x in owner.get(f"/families/{fam}").json().get("flats", [])}
    assert {u1, u2} <= flats, flats
    assert owner.post("/meetings/start", json={"family_id": "nope-" + suffix, "unit_id": u2}).status_code == 404


def test_family_size_edit_leaves_master(owner, suffix):
    tid, u1 = _flat(owner, suffix)
    fam = owner.post("/meetings/start", json={"unit_id": u1, "new_family": True, "name": f"tscheck-sim2-{suffix} Sz", "place": "Home"}).json()["family_id"]
    yf = owner.get(f"/families/{fam}/your-flat", params={"unit_id": u1})
    assert yf.status_code == 200, yf.text
    fam_j = owner.get(f"/families/{fam}").json()
    rooms = next(x for x in fam_j["flats"] if x["unit_id"] == u1).get("rooms") or []
    assert rooms, str(fam_j)[:400]
    rid = rooms[0]["room_id"]
    r = owner.patch(f"/families/{fam}/rooms", json={"unit_id": u1, "room_id": rid, "L": 17.5})
    assert r.status_code == 200, r.text
    fam_j = owner.get(f"/families/{fam}").json()
    assert next(x for x in fam_j["flats"] if x["unit_id"] == u1)["rooms"][0]["L"] == 17.5
    m = owner.get(f"/sim/flats/{u1}").json()
    assert m["rooms"][0]["L"] == 16, m["rooms"][0]
    assert "₹" not in yf.text


def test_best_fit_badges_and_tv(owner, suffix):
    tid, u1 = _flat(owner, suffix)
    s = owner.post("/meetings/start", json={"unit_id": u1, "new_family": True, "name": f"tscheck-sim2-{suffix} Fit", "place": "Home"}).json()
    d, txt = _styles(owner, s["family_id"], u1)
    assert "₹" not in txt
    fits = [st["fit"]["fits"] for st in d["styles"]]
    assert fits == sorted(fits, reverse=True), "Changes-needed card above a Fits card"
    for st in d["styles"]:
        f = st["fit"]
        if f["fits"]:
            assert f["badge"] == "Fits your home"
        else:
            assert f["badge"].startswith("Changes needed in "), f
            assert all("doesn't fit your" in ln and "we use" in ln for ln in f["lines"]), f["lines"]
    fit = owner.get(f"/families/{s['family_id']}/fit", params={"unit_id": u1})
    assert fit.status_code == 200, fit.text
    assert owner.patch(f"/present/{s['id']}", json={"chapter": "indesign", "focus": {"theme": "minimal"}}).status_code == 200
    code = owner.post(f"/present/{s['id']}/tv").json()["code"]
    tok = httpx.post(f"{BASE}/public/tv/claim", json={"code": code}).json()["token"]
    st = httpx.get(f"{BASE}/public/tv/state", params={"token": tok}, timeout=60)
    assert st.status_code == 200 and "₹" not in st.text and st.json()["chapter"] == "indesign"
    assert [x["style_id"] for x in st.json()["indesign"]["styles"]] == [x["style_id"] for x in d["styles"]]
    owner.post(f"/present/{s['id']}/tv/end")


def test_guest_no_sizes_hint_and_fm2b_off(owner):
    r = owner.post("/meetings/start", json={"place": "Office"})
    assert r.status_code == 200, r.text
    fid = r.json()["family_id"]
    fit = owner.get(f"/families/{fid}/fit").json()
    assert not fit.get("has_sizes") and "Add room sizes to see what fits" in str(fit), str(fit)[:300]
    s = owner.get("/fm2b/settings").json()
    assert not s.get("auto_fill"), s
