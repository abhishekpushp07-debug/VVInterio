"""HOME1 fixture 'uitest HOME1' (TEST-ONLY): Model A (Home link = the TEST-ONLY T-site, VV Connect v1), Model B (the Owner's real OLIVE link, not
connected), Model C (no Home link), a family meeting on each, plus a no-flat meeting. 0 paid AI; the OLIVE site is only linked, never copied.
Run: python e1_tests/uitest_home1_fixture.py   ·   --drop"""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, "/app/backend")
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db, make as make_card1  # noqa: E402
from uitest_hrt1_fixture import drop as drop_hrt1, vv_customers  # noqa: E402

NAME = "uitest HOME1"
OUT = "/app/memory/product/home1/fixture.json"
ROOMS = ["Living room", "Dining", "Master bedroom", "Kids' bedroom", "Kitchen", "Balcony"]
OLIVE = "https://vv-interio-olive-colour-studio.groovyvole65536.chatgpt.site/#living/5"
TSPACES = [{"id": "living", "name": "Living & Dining"}, {"id": "master", "name": "Master Bedroom"}, {"id": "kitchen", "name": "Kitchen"}, {"id": "puja", "name": "Puja Corner"}]


def base():
    return next(x.split("=", 1)[1].strip() for x in open("/app/frontend/.env") if x.startswith("REACT_APP_BACKEND_URL="))


def tsite():
    return f"{base()}/api/home1/tsite#living/1"


def drop():
    fx = json.load(open(OUT)) if os.path.exists(OUT) else {}
    for k in ("b", "c"):
        if fx.get(k, {}).get("model"):
            db.models.delete_one({"id": fx[k]["model"]})
    if fx.get("a", {}).get("model"):
        db.models.update_one({"id": fx["a"]["model"]}, {"$set": {"home_link": None}})
    drop_hrt1(NAME)


def mobile():
    return f"64{random.SystemRandom().randint(10000000, 99999999)}"


def noflat(o):
    c = o.post("/families", json={"name": f"{NAME} No flat", "mobile": mobile(), "consent": True})
    assert c.status_code == 200, c.text
    fid = c.json().get("id") or c.json()["family"]["id"]
    s = o.post(f"/families/{fid}/present")
    assert s.status_code == 200, s.text
    sid = s.json().get("id") or s.json().get("session", {}).get("id")
    return {"family": fid, "session": sid, "present": f"/present/{sid}"}


def family(o, d, label, unit=None):
    c = o.post(f"/vv/projects/{d['project']}/customers", json={"name": f"{NAME} {label}", "mobile": mobile(), **({"unit_id": unit} if unit else {})})
    assert c.status_code == 200, c.text
    s = o.post(f"/vv/customers/{c.json()['id']}/present", json={"unit_id": unit} if unit else {})
    assert s.status_code == 200, s.text
    sid = s.json().get("id") or s.json().get("session", {}).get("id")
    return {"family": c.json()["id"], "session": sid, "meet": f"/vv/meet/{sid}", "present": f"/present/{sid}"}


def model_on(o, tid, number, label, spaces):
    if not db.units.find_one({"tower_id": tid, "number": number}):
        assert o.post(f"/vv/towers/{tid}/paste", json={"text": number, "anyway": True}).status_code == 200
    u = db.units.find_one({"tower_id": tid, "number": number}, {"_id": 0, "id": 1})
    mm = o.post(f"/vv/towers/{tid}/models", json={"ref_unit_id": u["id"], "name": f"{NAME} {label}"})
    assert mm.status_code == 200, mm.text[:200]
    assert o.put(f"/vv/models/{mm.json()['id']}/spaces", json={"spaces": spaces}).status_code == 200
    return u["id"], mm.json()["id"]


def make():
    o = client_for("owner@vvinterio.test")
    d = make_card1(NAME)
    vc = vv_customers(d, NAME)
    ma = vc["A"]["model"]
    m = db.models.find_one({"id": ma}, {"_id": 0, "spaces": 1, "tower_id": 1, "site_id": 1})
    keep = [{"id": s["id"], "name": s["name"], "size_l": s.get("size_l"), "size_w": s.get("size_w")} for s in m["spaces"]]
    spaces = keep + [{"name": n, "size_l": 12, "size_w": 10} for n in ROOMS if n.lower() not in {k["name"].lower() for k in keep}]
    assert o.put(f"/vv/models/{ma}/spaces", json={"spaces": spaces}).status_code == 200
    plain = [{"name": n, "size_l": 12, "size_w": 10} for n in ROOMS]
    ub, mb = model_on(o, m["tower_id"], "105", "Model B (OLIVE)", plain)
    uc, mc = model_on(o, m["tower_id"], "106", "Model C (no Home link)", plain)
    assert o.put(f"/vv/models/{ma}/home-link", json={"url": tsite()}).status_code == 200
    r = o.put(f"/vv/models/{ma}/home-link/check", json={"url": tsite(), "connected": True, "spaces": TSPACES})
    assert r.status_code == 200, r.text[:300]
    assert o.put(f"/vv/models/{mb}/home-link", json={"url": OLIVE}).status_code == 200
    assert o.put(f"/vv/models/{mb}/home-link/check", json={"url": OLIVE, "connected": False, "spaces": []}).status_code == 200
    out = {"project": d["project"], "tower": m["tower_id"], "tsite": tsite(), "olive": OLIVE,
           "a": {**vc["A"], "model": ma, "matches": r.json()["link"]["check"]["spaces"]}, "a2": vc["B"],
           "b": {**family(o, d, "B (OLIVE)", ub), "unit": ub, "flat": "105", "model": mb},
           "c": {**family(o, d, "C (no Home link)", uc), "unit": uc, "flat": "106", "model": mc},
           "noflat": noflat(o)}
    json.dump(out, open(OUT, "w"), indent=1)
    return out


if __name__ == "__main__":
    if "--drop" in sys.argv:
        drop()
        print(json.dumps({"dropped": NAME}))
    else:
        print(json.dumps(make(), indent=1))
