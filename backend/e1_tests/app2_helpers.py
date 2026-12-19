"""APP2 (mobile) shared helpers: tscheck family on TS1-101, distinct JPEGs, spec upload."""
import io
import json
import random
import uuid

from PIL import Image

FLAT = "9544700e8afc"   # TS1-101
TOWER = "2a94f379da4c"  # TS1
GM = "5c8e99951de3"  # Green Meadows C-1102 (has a flat type; TS1-101 has none, so hearts need GM)


def jpg(seed=None, w=96, h=72):
    seed = seed if seed is not None else random.randint(0, 10**9)
    rnd = random.Random(seed)
    im = Image.new("RGB", (w, h), (rnd.randint(0, 255), rnd.randint(0, 255), rnd.randint(0, 255)))
    for _ in range(8):
        x, y = rnd.randint(0, w - 2), rnd.randint(0, h - 2)
        im.paste((rnd.randint(0, 255), rnd.randint(0, 255), rnd.randint(0, 255)), (x, y, min(w, x + w // 4), min(h, y + h // 4)))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=90)
    return b.getvalue()


def tag(c, group, name):
    return next(t for t in c.get(f"/tags?group={group}").json()["groups"][0]["tags"] if t["name"] == name)


def family(c, tag_="app2", unit=GM):
    name = f"tscheck-{tag_}-{uuid.uuid4().hex[:6]} family"
    mob = str(random.SystemRandom().choice([7, 8, 9])) + "".join(random.SystemRandom().choice("0123456789") for _ in range(9))
    r = c.post("/families", json={"name": name, "mobile": mob, "consent": True, "unit_id": unit})
    assert r.status_code == 200, r.text
    j = r.json()
    return {"id": j.get("id") or j["family"]["id"], "name": name, "ref": j.get("ref") or (j.get("family") or {}).get("ref")}


def upload(c, kind, pid, files, **form):
    return c.post(f"/spec/{kind}/{pid}/photos", data=form, files=[("files", f) for f in files])


def resolved(c, fid=FLAT):
    g = c.get(f"/spec/flats/{fid}/resolved").json()["groups"]
    return {x["id"]: x for gg in g for r in gg["rooms"] for x in r["items"]}


def heart(c, fid, value, unit=GM):
    h = c.get(f"/insp2/families/{fid}/hearts", params={"unit_id": unit}).json()
    if h["version"] is None:
        c.get(f"/families/{fid}/indesign", params={"unit_id": unit})
        h = c.get(f"/insp2/families/{fid}/hearts", params={"unit_id": unit}).json()
    return c.patch(f"/families/{fid}/selection", json={"unit_id": unit, "version": h["version"], "op": "insp_heart", "value": json.dumps(value)})
