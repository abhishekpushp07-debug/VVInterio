"""HOME H3 (REQ-3062–3066, 3083–3091): Home designs in the Summary, the Confirm fingerprint, the version freeze (own blocks + own picture / swatch
copies), the CONF3 guard (Home part fails → skipped + Ref, version still saves), Profile → Confirmed selections + changes, the books (design3 hero
order + Home fields, classic list, plain summary, Picture to follow), Book health, earlier versions / PDFs byte-identical, and H2-era versions.
Fixture: home1/fixture.json, family A (Model A, T-site)."""
import asyncio
import hashlib
import io
import json
import os
import random
import subprocess
import sys
import tempfile
import time

import pytest
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, "/app/backend")
from conftest import client_for  # noqa: E402
from uitest_live1_fixture import db  # noqa: E402
from aloop import run  # noqa: E402

FX = json.load(open("/app/memory/product/home1/fixture.json"))
A = FX["a"]
SID, FID, UID = A["session"], A["family"], A["unit"]
LINK = FX["tsite"].split("#")[0]


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module", autouse=True)
def _tidy():
    """The Home designs this run adds are removed afterwards (frozen version copies stay), so the family keeps its fixed set."""
    before = {d["id"] for d in db.home_designs.find({"family_id": FID}, {"id": 1})}
    yield
    new = [d["id"] for d in db.home_designs.find({"family_id": FID}, {"id": 1}) if d["id"] not in before]
    db.card1_selections.delete_many({"family_id": FID, "key": {"$in": [f"hdesign:{i}" for i in new]}})
    db.home_designs.delete_many({"id": {"$in": new}})


def heart(o, title, space=("kitchen", "Kitchen")):
    from PIL import ImageDraw
    im = Image.new("RGB", (900, 600), (45, 127, 122))  # a drawn room: teal wall, walnut floor, a unique accent stripe
    dr = ImageDraw.Draw(im)
    dr.rectangle((0, 420, 900, 600), fill=(107, 74, 50))
    x = random.randint(80, 640)
    dr.rectangle((x, 150, x + 160, 400), fill=(random.randint(150, 240), random.randint(120, 200), 90))
    b = io.BytesIO()
    im.save(b, "JPEG")
    sw = io.BytesIO()
    Image.new("RGB", (120, 80), (200, 180, 140)).save(sw, "JPEG")
    import base64
    meta = {"reqId": f"h3-{random.random()}", "space": {"id": space[0], "name": space[1]}, "title": title, "story": f"Story of {title}",
            "link": f"{LINK}#{space[0]}/2/c{random.randint(0, 10 ** 9)}-1-2-3", "colours": [{"part": "Wall", "name": "Teal", "hex": "#2D7F7A"}, {"part": "Floor", "name": "Walnut", "hex": "#6B4A32"}],
            "finishes": [{"where": "Wall", "finish": "Teal matt", "hex": "#2D7F7A"}, {"where": "Floor", "finish": "Walnut planks", "swatch": "data:image/jpeg;base64," + base64.b64encode(sw.getvalue()).decode()}]}
    r = o.post(f"/home2/{SID}/designs", data={"meta": json.dumps(meta)}, files={"picture": ("d.jpg", b.getvalue(), "image/jpeg")})
    assert r.status_code == 200, r.text
    return r.json()["design"]


def confirm(o):
    r = o.post(f"/card1/{SID}/confirm", json={"anyway": True})
    assert r.status_code == 200, r.text[:300]
    return db.pre5_versions.find_one({"family_id": FID, "unit_id": UID}, {"_id": 0}, sort=[("n", -1)])


def changed(o):
    return o.get(f"/card1/{SID}/hub").json()["version"]["changed"]


def make_pdf(o, v):
    before = len(v.get("pdfs") or [])
    assert o.post(f"/meet3/families/{FID}/versions/{v['id']}/pdf").status_code in (200, 202)
    for _ in range(120):
        vv = db.pre5_versions.find_one({"id": v["id"]}, {"_id": 0})
        if len(vv.get("pdfs") or []) > before:
            rec = vv["pdfs"][-1]
            d = o.get(f"/meet3/families/{FID}/versions/{v['id']}/pdf/{rec['rev']}")
            assert d.status_code == 200 and d.content[:4] == b"%PDF"
            return rec, d.content
        time.sleep(1)
    raise AssertionError("no PDF")


PROBE = """
import asyncio, json, sys
sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
from core import db
async def main(vid, what):
    v = await db.pre5_versions.find_one({"id": vid}, {"_id": 0})
    if what == "design3":
        import design3
        out = await design3.compose(v)
    else:
        import book2
        out = await book2.vv_rich(v["family_id"], v["unit_id"], v.get("lst") or [], v["n"], v["at"], frozen=v["rich"])
    print(json.dumps(out, default=str))
asyncio.run(main(sys.argv[1], sys.argv[2]))
"""


def probe(vid, what):  # its own process: no event loop shared with other suites
    r = subprocess.run([sys.executable, "-c", PROBE, vid, what], capture_output=True, text=True, timeout=120, cwd="/app/backend")
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def text_of(pdf):
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(pdf)
        f.flush()
        return subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, text=True, timeout=60).stdout


@pytest.fixture(scope="module")
def ctx(o):
    db.settings.update_one({"id": "home3_test"}, {"$set": {"fail_freeze": False}}, upsert=True)
    old = db.pre5_versions.find_one({"family_id": FID, "unit_id": UID, "home": {"$exists": False}}, {"_id": 0}, sort=[("n", -1)])
    d1 = heart(o, "Sage Morning")
    v = confirm(o)
    yield {"old": old, "v": v, "d1": d1}
    db.settings.update_one({"id": "home3_test"}, {"$set": {"fail_freeze": False}}, upsert=True)


def test_summary_has_home_items_per_space(o, ctx):
    h = o.get(f"/card1/{SID}/hub").json()
    k = next(sp for sp in h["spaces"] if sp["name"] == "Kitchen")
    assert any(x["title"] == "Sage Morning" and x["colours"] == ["#2D7F7A", "#6B4A32"] and x["asset_id"] for x in k["homes"])
    assert not any(x.get("label") == "Home design" for sp in h["spaces"] for x in sp["extras"]) and "price" not in json.dumps(k["homes"]).lower()


def test_version_blocks_with_own_copies(o, ctx):
    v = ctx["v"]
    hearted = db.card1_selections.count_documents({"family_id": FID, "unit_id": UID, "kind": "home"})
    assert len(v["home"]) == hearted and not [s for s in v.get("skipped") or [] if "home" in s.get("part", "")]
    b = next(x for x in v["home"] if x["title"] == "Sage Morning")
    assert b["room"] == "Kitchen" and b["story"] == "Story of Sage Morning" and b["colours"][0]["hex"] == "#2D7F7A" and b["link"].startswith(LINK)
    assert b["picture_asset"] != b["from_asset"]
    a = db.assets.find_one({"id": b["picture_asset"]})
    assert a["source"] == "home3" and a["copy_of"] == b["from_asset"] and a["version_id"] == v["id"]
    assert all(x["path"].startswith(f"home3/v/{v['id']}/") or f"home3/v/{v['id']}/" in x["path"] for x in a["variants"].values())
    from storage import get_object
    orig = db.assets.find_one({"id": b["from_asset"]})
    k = next(iter(a["variants"]))
    assert hashlib.sha256(get_object(a["variants"][k]["path"])[0]).hexdigest() == hashlib.sha256(get_object(orig["variants"][k]["path"])[0]).hexdigest()
    sw = next(f for f in b["finishes"] if f.get("swatch_asset"))
    assert db.assets.find_one({"id": sw["swatch_asset"]})["source"] == "home3"
    assert v["rich"]["home"] == v["home"]  # the classic book reads the same frozen blocks


def test_fingerprint_heart_note_remove_and_earlier_untouched(o, ctx):
    v = ctx["v"]
    assert changed(o) is False
    rec, pdf1 = make_pdf(o, v)
    v_doc = json.dumps(db.pre5_versions.find_one({"id": v["id"]}, {"_id": 0, "pdfs": 0}), sort_keys=True, default=str)
    d2 = heart(o, "Ochre Evening")
    assert changed(o) is True  # a new heart
    v2 = confirm(o)
    assert v2["n"] == v["n"] + 1 and any(x["title"] == "Ochre Evening" for x in v2["home"])
    n = o.put(f"/note2/{SID}/item", json={"key": d2["key"], "text": "Warmer ochre please", "title": d2["title"], "room": d2["room_id"]})
    assert n.status_code == 200 and changed(o) is True  # a note
    v3 = confirm(o)
    assert next(x for x in v3["home"] if x["key"] == d2["key"])["note"]
    r = o.delete(f"/home2/{SID}/designs/{ctx['d1']['id']}")
    assert r.status_code == 200 and changed(o) is True  # a removal
    v4 = confirm(o)
    assert not any(x["key"] == ctx["d1"]["key"] for x in v4["home"])
    assert json.dumps(db.pre5_versions.find_one({"id": v["id"]}, {"_id": 0, "pdfs": 0}), sort_keys=True, default=str) == v_doc  # REQ-3091
    again = o.get(f"/meet3/families/{FID}/versions/{v['id']}/pdf/{rec['rev']}").content
    assert hashlib.sha256(again).hexdigest() == hashlib.sha256(pdf1).hexdigest()  # Q-3030: 0 bytes changed
    c = o.get(f"/meet3/families/{FID}/confirmed").json()
    rows = {r["n"]: r for r in c["rows"] if r.get("n")}
    assert [x["title"] for x in rows[v2["n"]]["home_changes"]["added"]] == ["Ochre Evening"]
    assert [x["title"] for x in rows[v3["n"]]["home_changes"]["noted"]] == ["Ochre Evening"]
    assert [x["title"] for x in rows[v4["n"]]["home_changes"]["removed"]] == ["Sage Morning"]
    assert any(h["title"] == "Ochre Evening" for h in rows[v4["n"]]["home"])
    ctx["v4"] = v4


def test_design_book_room_hero_and_fields(o, ctx):
    v = ctx["v4"]
    book = probe(v["id"], "design3")
    k = next(p for p in book["pages"] if p["kind"] == "d3_room" and p["title"] == "Kitchen")
    latest = [b for b in v["home"] if b["room"] == "Kitchen"][-1]
    assert k["home_hero"] == latest["picture_asset"] and k["look"] == latest["title"]  # REQ-3087
    assert k["swatches"][0]["hex"] == "#2D7F7A" and "Walnut planks" in k["materials"] and k["home"]["finishes"][1]["swatch"]
    rec, pdf = make_pdf(o, v)
    assert rec["design"] == "new" and not rec.get("failed_stages")
    t = text_of(pdf)
    assert "Ochre Evening" in t and "FINISHES" in t.upper() and "Walnut planks" in t and "Warmer ochre please" in t and "₹" not in t


def test_picture_to_follow_and_staff_missing_entry(o, ctx):
    v = ctx["v4"]
    i = max(j for j, x in enumerate(v["home"]) if x["room"] == "Kitchen")
    real = v["home"][i]["picture_asset"]
    db.pre5_versions.update_one({"id": v["id"]}, {"$set": {f"home.{i}.picture_asset": "gone-test-copy"}})  # TEST: the frozen copy can't be read
    try:
        rec, pdf = make_pdf(o, db.pre5_versions.find_one({"id": v["id"]}, {"_id": 0}))
        assert "Picture to follow" in text_of(pdf)
        assert any("Home design picture" in m for m in rec.get("missing") or []), rec.get("missing")
    finally:
        db.pre5_versions.update_one({"id": v["id"]}, {"$set": {f"home.{i}.picture_asset": real}})


def test_confirm_guard_home_part_fails(o, ctx):
    assert client_for("designer@vvinterio.test").put("/home2/test/freeze-fail-switch", json={"fail_freeze": True}).status_code == 403
    assert o.put("/home2/test/freeze-fail-switch", json={"fail_freeze": True}).status_code == 200
    try:
        heart(o, "Plum Dusk")
        v = confirm(o)
        sk = [s for s in v.get("skipped") or [] if s.get("part") == "home designs"]
        assert v["home"] == [] and sk and sk[0].get("ref"), v.get("skipped")
        time.sleep(0.3)
        assert db.error_log.find_one({"refs": sk[0]["ref"]})
    finally:
        o.put("/home2/test/freeze-fail-switch", json={"fail_freeze": False})


def test_classic_plain_and_old_versions(o, ctx):
    import bookplain
    v = ctx["v4"]
    t = text_of(bookplain.render(v, "Test", "103"))
    assert "Home design" in t and "Ochre Evening" in t
    book = probe(v["id"], "classic")
    assert "Home designs" in json.dumps(book, default=str) and "Ochre Evening" in json.dumps(book, default=str)
    old = ctx["old"]
    if old:  # an H2-era version: generic picks, no Home blocks — unchanged and still builds
        assert "home" not in old
        rec, pdf = make_pdf(o, old)
        assert not rec.get("failed_stages")


def test_book_health_home_line(o):
    h = o.get("/meet3/health").json()
    line = next(c for c in h["checks"] if c["name"] == "Home design sample")
    assert line["ok"], line
