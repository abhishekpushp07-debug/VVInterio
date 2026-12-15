"""UPGRADE proof: python upgrade_proof.py create <port>  (on the LIVE code, commit 8f89de7)  ·  python upgrade_proof.py verify <port1> <port2>  (on today's code)
Scratch DB vv_upgrade_check only."""
import hashlib
import json
import sys
import urllib.error
import urllib.request

from dotenv import dotenv_values
from pymongo import MongoClient

E = dotenv_values("/app/backend/.env")
PW = E["SEED_STAFF_PASSWORD"]
DB = MongoClient(E["MONGO_URL"])["vv_upgrade_check"]
FIX = "/app/test_reports/lg/upgrade_fixture.json"
STAFF = ("upgrade.staff@vvinterio.test", "Temp-Upgrade-123", "Changed-Upgrade-456")


def call(port, method, path, body=None, tok=None, raw=False):
    r = urllib.request.Request(f"http://127.0.0.1:{port}/api{path}", data=json.dumps(body).encode() if body is not None else None, method=method,
                               headers={"Content-Type": "application/json", **({"Authorization": f"Bearer {tok}"} if tok else {})})
    try:
        with urllib.request.urlopen(r, timeout=180) as x:
            d = x.read()
            return x.status, (d if raw else json.loads(d or b"{}"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def h(doc):
    return hashlib.sha256(json.dumps(doc, sort_keys=True, default=str).encode()).hexdigest()[:16]


def snapshot(f):
    return {"family": h(DB.projects.find_one({"id": f["fid"]}, {"_id": 0})), "unit": h(DB.units.find_one({"id": f["unit"]}, {"_id": 0})),
            "flat_type": h(DB.layouts.find_one({"id": f["lid"]}, {"_id": 0})), "flat_type_rev": h(DB.layout_revs.find_one({"layout_id": f["lid"]}, {"_id": 0})),
            "project": h(DB.sites.find_one({"id": f["sid"]}, {"_id": 0})), "staff_user": h(DB.users.find_one({"email": STAFF[0]}, {"_id": 0}))}


def create(port):
    tok = call(port, "POST", "/auth/login", {"email": "owner@vvinterio.test", "password": PW})[1]["token"]
    s, p = call(port, "POST", "/masters/projects", {"name": "Upgrade Proof Residency", "city": "Pune"}, tok)
    sid = p["id"]
    rooms = [("Living", "living", 16, 12), ("Kitchen", "kitchen", 10, 8), ("Master Bedroom", "master_bedroom", 13, 11), ("Bedroom 2", "bedroom", 11, 10), ("Balcony", "balcony", 8, 4)]
    s, lt = call(port, "POST", f"/societies/{sid}/flat-types", {"code": "UP2", "name": "Upgrade 2BHK", "bhk": "2 BHK", "carpet_sqft": 850,
                                                                   "rooms": [{"name": n, "area_type": a, "L": L, "W": W} for n, a, L, W in rooms]}, tok)
    assert s == 200, lt
    s, t = call(port, "POST", f"/masters/projects/{sid}/towers", {"code": "A", "name": "Tower A", "floor_to": 1, "flats_per_floor": 1, "stacks": {"01": "UP2"}, "confirm": True}, tok)
    assert s == 200, t
    unit = DB.units.find_one({"site_id": sid}, {"_id": 0})
    s, fam = call(port, "POST", "/families", {"name": "Suman Uncle test", "mobile": "9876509955", "unit_id": unit["id"]}, tok)
    assert s == 200, fam
    fid = fam["id"]
    v = call(port, "GET", f"/families/{fid}/customise", tok=tok)[1]["version"]
    s, r = call(port, "PATCH", f"/families/{fid}/selection", {"version": v, "op": "choose", "style_id": "minimal-1"}, tok)
    assert s == 200, r
    s, c = call(port, "POST", f"/families/{fid}/confirm", tok=tok)
    assert s == 200, c
    s, pdf = call(port, "GET", f"/families/{fid}/selections/{c['ref']}/pdf", tok=tok, raw=True)
    s, pe = call(port, "POST", "/people", {"name": "Upgrade Staff", "email": STAFF[0], "role": "Consultant", "branch": "Main showroom", "password": STAFF[1]}, tok)
    assert s == 200, pe
    st = call(port, "POST", "/auth/login", {"email": STAFF[0], "password": STAFF[1]})[1]["token"]
    s, r = call(port, "POST", "/auth/password", {"current_password": STAFF[1], "new_password": STAFF[2], "confirm_password": STAFF[2]}, st)
    assert s == 200, r
    f = {"sid": sid, "lid": DB.layouts.find_one({"site_id": sid, "code": "UP2"})["id"], "unit": unit["id"], "fid": fid, "ref": c["ref"],
         "pdf_sha": hashlib.sha256(pdf).hexdigest(), "pdf_bytes": len(pdf)}
    f["snap"] = snapshot(f)
    f["looks_before"] = DB.packages.count_documents({"layout_id": f["lid"]})
    f["fit_before"] = DB.fit_layouts.count_documents({"layout_id": f["lid"]})
    json.dump(f, open(FIX, "w"), indent=1)
    print(json.dumps(f, indent=1))


def verify(p1, p2):
    f = json.load(open(FIX))
    out = {}
    dups = {}
    for c in DB.list_collection_names():
        ids = [x.get("id") for x in DB[c].find({"id": {"$exists": True}}, {"id": 1})]
        if len(ids) != len(set(ids)):
            dups[c] = len(ids) - len(set(ids))
    for c, k in (("users", "email"), ("boards", "code"), ("items", "key")):
        v = [x.get(k) for x in DB[c].find({k: {"$exists": True}}, {k: 1})]
        if len(v) != len(set(v)):
            dups[c + "." + k] = len(v) - len(set(v))
    out["duplicates"] = dups or 0
    snap = snapshot(f)
    out["unchanged"] = {k: snap[k] == f["snap"][k] for k in snap}
    tok = call(p1, "POST", "/auth/login", {"email": "owner@vvinterio.test", "password": PW})[1]["token"]
    s, pdf = call(p2, "GET", f"/families/{f['fid']}/selections/{f['ref']}/pdf", tok=tok, raw=True)
    out["frozen_pdf_identical"] = s == 200 and hashlib.sha256(pdf).hexdigest() == f["pdf_sha"]
    out["staff_new_password_ok"] = call(p2, "POST", "/auth/login", {"email": STAFF[0], "password": STAFF[2]})[0] == 200
    out["staff_old_password_refused"] = call(p2, "POST", "/auth/login", {"email": STAFF[0], "password": STAFF[1]})[0] != 200
    out["new_flat_type"] = {"looks": DB.packages.count_documents({"layout_id": f["lid"]}), "looks_before": f["looks_before"],
                            "fitted": DB.fit_layouts.count_documents({"layout_id": f["lid"]}), "fitted_before": f["fit_before"]}
    out["pictures"] = DB.pictures.count_documents({})
    o = DB.layouts.find_one({"code": "OWNER-3BHK"}, {"_id": 0, "id": 1, "site_id": 1})
    out["owner_3bhk_in_library"] = bool(o) and o["site_id"] is None
    for port in (p1, p2):
        st = call(port, "GET", "/boot/status", tok=tok)[1]
        out[f"boot_{port}"] = {"state": st.get("state"), "failed": [x["step"] for x in st.get("steps", []) if not x["ok"]]}
    s, pres = call(p2, "POST", f"/families/{f['fid']}/present", {}, tok)
    s, fit = call(p2, "GET", f"/fit/layouts/{f['lid']}", tok=tok)
    opts = sum(len(c.get("options", [])) for r in fit.get("rooms", []) for c in r.get("categories", []))
    s, ind = call(p2, "GET", f"/present/{pres['id']}", tok=tok)
    blob = json.dumps(ind).lower()
    out["meeting"] = {"present_started": bool(pres.get("id")), "fits_my_rooms_options": opts, "price_words_in_meeting": sum(blob.count(w) for w in ("price", "₹", "budget"))}
    print(json.dumps(out, indent=1))
    json.dump(out, open(f"/app/test_reports/lg/upgrade_verify_{sys.argv[-1]}.json", "w"), indent=1)


if __name__ == "__main__":
    create(int(sys.argv[2])) if sys.argv[1] == "create" else verify(int(sys.argv[2]), int(sys.argv[3]))
