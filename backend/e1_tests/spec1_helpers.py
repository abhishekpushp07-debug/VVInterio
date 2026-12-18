import io
import time

from PIL import Image

ROOMS = [{"tab": "living_dining", "name": "Living + Dining", "L": 15, "W": 12}, {"tab": "master", "name": "Master bedroom", "L": 14, "W": 12}]


def jpg(seed, w=64, h=48):
    b = io.BytesIO()
    Image.new("RGB", (w, h), ((seed * 37) % 255, (seed * 91) % 255, (seed * 13) % 255)).save(b, "JPEG")
    return b.getvalue()


def society(c, suffix, towers="T1-T2", flats=("101", "201", "301")):
    """A tscheck society with towers × flats: {"sid", "towers": {code: id}, "flats": {code: {flat code: id}}}."""
    r = c.post("/sim/societies", json={"name": f"tscheck-spec1-{suffix}", "city": "Pune"})
    assert r.status_code == 200, r.text
    sid = r.json()["id"]
    assert c.post(f"/sim/societies/{sid}/towers", json={"names": towers}).status_code == 200
    tw = {t["code"]: t["id"] for t in c.get(f"/sim/societies/{sid}").json()["towers"]}
    fl = {}
    for code, tid in tw.items():
        for f in flats:
            r = c.post(f"/sim/towers/{tid}/flats", json={"code": f, "rooms": ROOMS})
            assert r.status_code == 200, r.text
            fl.setdefault(code, {})[f] = r.json()["id"]
    return {"sid": sid, "towers": tw, "flats": fl}


def wait_ready(c, ids, secs=90):
    t0 = time.time()
    for fid in ids:
        while not c.get(f"/sim/flats/{fid}").json().get("ready") and time.time() - t0 < secs:
            time.sleep(2)


def cat(c, name):
    return next(t for t in c.get("/tags?group=categories").json()["groups"][0]["tags"] if t["name"] == name)


def room(c, name):
    return next(t for t in c.get("/tags?group=rooms").json()["groups"][0]["tags"] if t["name"] == name)


def up(c, kind, pid, cat_id, files, **form):
    r = c.post(f"/spec/{kind}/{pid}/photos", data={"category_id": cat_id, **form}, files=[("files", f) for f in files])
    assert r.status_code == 200, r.text
    return r.json()


def resolved_ids(c, fid):
    g = c.get(f"/spec/flats/{fid}/resolved").json()["groups"]
    return {x["id"]: x for gg in g for r in gg["rooms"] for x in r["items"]}
