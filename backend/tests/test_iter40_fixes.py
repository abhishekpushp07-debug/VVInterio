# Iter40: retest of iteration_39 fixes — per-design picture marks (family 1741ed7d2279), analytics, visit look code
import os
import requests
import pytest

BASE = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL")][0].rstrip("/") + "/api"
FID = "1741ed7d2279"
PW = __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]


def login(email):
    r = requests.post(f"{BASE}/auth/login", json={"email": email, "password": PW}, timeout=30)
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(scope="module")
def cons():
    return login("consultant@vvinterio.test")


@pytest.fixture(scope="module")
def owner():
    return login("owner@vvinterio.test")


def view(h, theme):
    r = requests.get(f"{BASE}/families/{FID}/indesign?theme={theme}", headers=h, timeout=30)
    assert r.status_code == 200
    return r.json()


def find_shared(h):
    for theme in ("minimal", "modern", "royal", "luxe"):
        v = view(h, theme)
        seen = {}
        # prefer pair where minimal-6 is involved
        for s in v["styles"]:
            for x in s.get("strip") or []:
                seen.setdefault(x["picture"]["id"], []).append(s["style_id"])
        pairs = [(pid, ss) for pid, ss in seen.items() if len(set(ss)) > 1]
        pref = [p for p in pairs if "minimal-6" in p[1]]
        if pref or pairs:
            pid, ss = (pref or pairs)[0]
            a = "minimal-6" if "minimal-6" in ss else ss[0]
            b = [x for x in ss if x != a][0]
            return theme, pid, a, b
    return None


# FIX 1: marks per design on family 1741ed7d2279 + analytics attribution
def test_per_design_marks_and_analytics(cons, owner):
    pair = find_shared(cons)
    if not pair:
        pytest.skip("no shared picture between designs on family 1741ed7d2279")
    theme, pid, a, b = pair
    print("shared pair", pair)
    before = requests.get(f"{BASE}/designs/analytics?include_demo=true", headers=owner, timeout=30).json()
    hb = {r["design_id"]: r["picture_hearts"] for r in before["designs"]}

    def patch(val):
        return requests.patch(f"{BASE}/families/{FID}/selection", headers=cons, timeout=30,
                              json={"op": "react_pic", "style_id": a, "target_id": pid, "value": val, "version": view(cons, theme)["version"]})
    r = patch("love")
    assert r.status_code == 200, r.text
    try:
        st = {s["style_id"]: s for s in view(cons, theme)["styles"]}
        assert st[a]["pic_reactions"].get(pid) == "love"
        assert pid not in st[b]["pic_reactions"], "mark leaked to other design"
        after = requests.get(f"{BASE}/designs/analytics?include_demo=true", headers=owner, timeout=30).json()
        ha = {r["design_id"]: r["picture_hearts"] for r in after["designs"]}
        assert ha.get(a, 0) == hb.get(a, 0) + 1
        assert ha.get(b, 0) == hb.get(b, 0)
        p = [x for x in after["pictures"] if x["picture_id"] == pid and x["design_id"] == a]
        print("analytics picture row", p[:1])
    finally:
        assert patch(None).status_code == 200
    st = {s["style_id"]: s for s in view(cons, theme)["styles"]}
    assert pid not in st[a]["pic_reactions"]


def test_react_pic_wrong_design_rejected(cons):
    v = view(cons, "minimal")
    r = requests.patch(f"{BASE}/families/{FID}/selection", headers=cons, timeout=30,
                       json={"op": "react_pic", "style_id": "minimal-6", "target_id": "nope-picture", "value": "love", "version": v["version"]})
    assert r.status_code == 400


# FIX 2: openapi schema documents look accepting code or style id
def test_confirm_schema_look():
    o = requests.get(f"{BASE}/openapi.json", timeout=30)
    if o.status_code != 200:
        o = requests.get(BASE.rsplit("/api", 1)[0] + "/openapi.json", timeout=30)
    sch = o.json()["components"]["schemas"]
    s = (sch.get("ConfirmIn") or sch["visits__ConfirmIn"])["properties"]["look"]  # TST1: a later phase added a second ConfirmIn, so FastAPI prefixes it
    assert "minimal-6" in s.get("description", "")


# FIX 2: real hold -> confirm with look=minimal-6 -> verify look_code -> cancel
def test_book_visit_with_style_id_look(owner):
    sl = requests.get(f"{BASE}/public/visits/slots?type=showroom", timeout=30).json()
    days = [d for d in sl.get("days", []) if d.get("slots")]
    if not days:
        pytest.skip("no free slots")
    slot = days[-1]["slots"][-1]
    start = slot["start"] if isinstance(slot, dict) else slot
    h = requests.post(f"{BASE}/public/visits/hold", json={"type": "showroom", "start": start}, timeout=30)
    assert h.status_code == 200, h.text
    hold = h.json()
    hid = hold.get("hold_id") or hold.get("id")
    c = requests.post(f"{BASE}/public/visits/confirm", timeout=30, json={"hold_id": hid, "name": "TEST_ Look Visitor", "phone": "9000000417",
                                                                     "society": "TEST_ Society", "flat": "T1", "look": "minimal-6"})
    assert c.status_code == 200, c.text
    ref = c.json()["ref"]
    print("hold resp", hold)
    vid = hid
    vj = requests.get(f"{BASE}/visits/{vid}", headers=owner, timeout=30).json()
    vj = vj.get("visit", vj)
    v = [vj] if vj.get("ref") == ref else []
    assert v, f"visit detail mismatch {str(vj)[:200]}"
    print("visit", ref, vid, "lead", v[0].get("lead_id") if v else None)
    try:
        if v and v[0].get("lead_id"):
            lr = requests.get(f"{BASE}/leads/{v[0]['lead_id']}", headers=owner, timeout=30)
            print("lead status", lr.status_code)
            lj = lr.json()
            lead = lj.get("lead", lj)
            print("look_code (not exposed by lead detail API)", lead.get("look_code"))
            hist = str(lj)
            assert "Wants the look MIN-06" in hist
    finally:
        cr = requests.post(f"{BASE}/visits/{vid}/cancel", headers=owner, json={"reason": "TEST_ automated retest cleanup"}, timeout=30)
        print("cancel", cr.status_code, cr.text[:150])
        assert cr.status_code == 200
