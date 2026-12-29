"""HOME H2 (REQ-3050–3061, 3067, 3068, 3078–3081): Home design hearts. Covers capture validation (Pillow re-encode, JPEG/PNG/WebP only, ≤ 8 MB,
Ref in the Error log), object-storage refs only (no Base64 in MongoDB), sha dedupe, roles, idempotency, space mapping + "Which space is this for?"
remembered per model, many per space, remove + Undo, item notes, the screenshot fallback (≤ 25 MB, HEIC refused), forged origin, the
server-fail switch, Heart page / share link rows, and a Summary / Confirm / PDF smoke with a Home heart present. Fixture: home1/fixture.json."""
import io
import json
import os
import random
import sys
import time

import pytest
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, "/app/backend")
from conftest import client_for  # noqa: E402
from uitest_live1_fixture import db  # noqa: E402

FX = json.load(open("/app/memory/product/home1/fixture.json"))
A, B, C = FX["a"], FX["b"], FX["c"]
SID, MID, TS = A["session"], A["model"], FX["tsite"]
BASE_LINK = TS.split("#")[0]


def pic(fmt="JPEG", size=(640, 400), seed=None):
    im = Image.new("RGB", size, (random.Random(seed).randint(0, 255), 120, 90))
    b = io.BytesIO()
    im.save(b, fmt)
    return b.getvalue()


def swatch():
    import base64
    return "data:image/jpeg;base64," + base64.b64encode(pic(size=(120, 80), seed=7)).decode()


def meta(space=("kitchen", "Kitchen"), link=None, req=None, **kw):
    return {"reqId": req or f"t-{random.random()}", "space": {"id": space[0], "name": space[1]}, "title": kw.get("title", "Coastal Haze"), "story": "A test story",
            "link": link or f"{BASE_LINK}#{space[0]}/{random.randint(1, 5)}/c{random.randint(0, 10 ** 9)}-1-2-3",
            "colours": [{"part": "Wall", "name": "Teal", "hex": "#2D7F7A"}, {"part": "Floor", "name": "Walnut", "hex": "#6b4a32"}, {"part": "x", "name": "bad", "hex": "teal"}],
            "finishes": [{"where": "Wall", "finish": "Teal matt", "hex": "#2D7F7A"}, {"where": "Floor", "finish": "Walnut planks", "swatch": swatch()}, {"where": "Bad", "finish": "x", "swatch": "data:text/plain;base64,SGk="}]}


def post(o, m, data=None, room=None, sid=SID, name="design.jpg", ctype="image/jpeg"):
    files = {"picture": (name, data if data is not None else pic(seed=random.random()), ctype)}
    form = {"meta": json.dumps(m), **({"room_id": room} if room else {})}
    return o.post(f"/home2/{sid}/designs", data=form, files=files)


def others():
    return sorted(json.dumps(r, sort_keys=True, default=str) for r in db.card1_selections.find({"kind": {"$ne": "home"}}, {"_id": 0}))


@pytest.fixture(scope="module", autouse=True)
def guard():
    a0 = db.ai_calls.count_documents({"mock": {"$ne": True}})
    o0, v0, n0 = others(), db.pre5_versions.count_documents({"family_id": {"$nin": [A["family"]]}}), db.note2_notes.count_documents({"key": {"$not": {"$regex": "hdesign:"}}}) if "note2_notes" in db.list_collection_names() else 0
    db.settings.update_one({"id": "home2_test"}, {"$set": {"fail_save": False}}, upsert=True)
    yield
    db.settings.update_one({"id": "home2_test"}, {"$set": {"fail_save": False}}, upsert=True)
    db.models.update_one({"id": MID}, {"$set": {"home_link.matches.puja": None}})
    assert others() == o0  # JRN-2291: other hearts (products, patterns, IND4 boards, vibes, jewels) unchanged
    assert db.pre5_versions.count_documents({"family_id": {"$nin": [A["family"]]}}) == v0
    assert db.ai_calls.count_documents({"mock": {"$ne": True}}) == a0


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


def test_capture_saves_one_heart_with_refs_only(o):
    r = post(o, meta())
    assert r.status_code == 200, r.text
    d = r.json()["design"]
    assert d["room"] == "Kitchen" and d["title"] == "Coastal Haze" and len(d["colours"]) == 2 and d["colours"][1]["hex"] == "#6B4A32"
    assert [f["where"] for f in d["finishes"]] == ["Wall", "Floor", "Bad"] and d["finishes"][1]["swatch_asset"] and "swatch_asset" not in d["finishes"][2]
    sel = db.card1_selections.find_one({"key": d["key"]}, {"_id": 0})
    assert sel["kind"] == "home" and sel["asset_id"] == d["picture_asset"] and sel["room_id"] == d["room_id"]
    a = db.assets.find_one({"id": d["picture_asset"]})
    assert a["source"] == "home2" and a.get("variants")
    blob = json.dumps([db.home_designs.find_one({"id": d["id"]}, {"_id": 0}), sel], default=str)
    assert "base64" not in blob and "data:" not in blob and len(blob) < 6000  # REQ-3053: refs, never Base64


def test_same_picture_is_stored_once(o):
    data = pic(seed=42)
    a1 = post(o, meta(), data).json()["design"]["picture_asset"]
    a2 = post(o, meta(), data).json()["design"]["picture_asset"]
    assert a1 == a2


def test_double_tap_saves_one(o):
    m = meta()
    n0 = db.home_designs.count_documents({"family_id": A["family"]})
    r1, r2 = post(o, m), post(o, m)  # same reqId
    m2 = {**m, "reqId": f"other-{random.random()}"}
    r3 = post(o, m2)  # a second tap within 2 s on the same design
    assert r1.json()["design"]["id"] == r2.json()["design"]["id"] == r3.json()["design"]["id"] and r2.json()["again"] and r3.json()["again"]
    assert db.home_designs.count_documents({"family_id": A["family"]}) == n0 + 1
    time.sleep(2.2)
    assert post(o, m2 | {"reqId": f"later-{random.random()}"}).json()["again"] is False  # later, on purpose: another design


def test_many_per_space(o):
    k0 = db.card1_selections.count_documents({"family_id": A["family"], "kind": "home", "room": "Kitchen"})
    for i in range(2):
        assert post(o, meta(title=f"Look {i}")).status_code == 200
    assert db.card1_selections.count_documents({"family_id": A["family"], "kind": "home", "room": "Kitchen"}) == k0 + 2


@pytest.mark.parametrize("case", ["text", "gif", "big", "empty", "heic"])
def test_bad_pictures_refused_with_ref_in_error_log(o, case):
    data = {"text": b"hello world", "gif": pic("GIF"), "big": os.urandom(8 * 1024 * 1024 + 10), "empty": b"",
            "heic": b"\x00\x00\x00\x18ftypheic\x00\x00\x00\x00mif1heic" + b"0" * 100}[case]
    n0 = db.home_designs.count_documents({})
    r = post(o, meta(), data)
    assert r.status_code in (400, 413, 415), (case, r.status_code, r.text[:200])
    msg, ref = r.json()["error"]["message"], r.json()["error"]["reference"]
    assert f"Ref {ref}" in msg
    time.sleep(0.3)
    assert db.error_log.find_one({"refs": ref}), ref  # REQ-3054: the Ref is in the Studio Error log
    assert db.home_designs.count_documents({}) == n0


@pytest.mark.parametrize("fmt", ["PNG", "WEBP"])
def test_png_and_webp_accepted_and_reencoded(o, fmt):
    d = post(o, meta(), pic(fmt, seed=fmt), name=f"d.{fmt.lower()}", ctype=f"image/{fmt.lower()}").json()["design"]
    assert db.assets.find_one({"id": d["picture_asset"]})["source"] == "home2"


def test_forged_origin_and_bad_meta(o):
    r = post(o, meta(link="https://evil.example.org/#living/1"))
    assert r.status_code == 400 and "isn't from this flat's Home site" in r.json()["error"]["message"]
    r = o.post(f"/home2/{SID}/designs", data={"meta": "not json"}, files={"picture": ("a.jpg", pic(), "image/jpeg")})
    assert r.status_code == 400
    assert post(o, meta(), sid=C["session"]).json()["error"]["code"] == "no_home"


def test_unmatched_space_asks_once_and_is_remembered(o):
    db.models.update_one({"id": MID}, {"$set": {"home_link.matches.puja": None}})
    r = post(o, meta(space=("puja", "Puja Corner")))
    assert r.status_code == 409 and r.json()["error"]["code"] == "which_space"
    bal = next(s["id"] for s in db.models.find_one({"id": MID})["spaces"] if s["name"] == "Balcony")
    r = post(o, meta(space=("puja", "Puja Corner")), room=bal)
    assert r.status_code == 200 and r.json()["design"]["room"] == "Balcony"
    assert db.models.find_one({"id": MID})["home_link"]["matches"]["puja"] == bal
    assert post(o, meta(space=("puja", "Puja Corner"))).json()["design"]["room"] == "Balcony"  # not asked again
    assert post(o, meta(space=("puja", "Puja Corner")), room="nope").status_code == 400


def test_remove_undo_and_item_note(o):
    d = post(o, meta()).json()["design"]
    n = o.put(f"/note2/{SID}/item", json={"key": d["key"], "text": "Make the wall a shade lighter", "title": d["title"], "room": d["room_id"]})
    assert n.status_code == 200, n.text
    r = o.delete(f"/home2/{SID}/designs/{d['id']}")
    assert r.status_code == 200 and not db.card1_selections.find_one({"key": d["key"]})
    assert o.delete(f"/home2/{SID}/designs/{d['id']}").status_code == 404
    assert o.post(f"/hrt1/{SID}/undo", json={"undo_id": r.json()["undo_id"]}).status_code == 200
    assert db.card1_selections.find_one({"key": d["key"]})["kind"] == "home"
    ls = o.get(f"/home2/{SID}/designs").json()
    assert any(x["id"] == d["id"] and x["hearted"] for x in ls["designs"]) and len(ls["spaces"]) >= 6


def test_roles(o):
    assert post(client_for("estimator@vvinterio.test"), meta()).status_code == 403
    assert post(client_for("consultant@vvinterio.test"), meta()).status_code == 200


def test_screenshot_fallback_on_olive(o):
    sid = B["session"]
    room = db.models.find_one({"id": B["model"]})["spaces"][0]["id"]
    ok = o.post(f"/home2/{sid}/screenshots", data={"room_id": room, "name": "Our final living"}, files={"file": ("shot.png", pic("PNG", (1200, 800), 3), "image/png")})
    assert ok.status_code == 200, ok.text
    d = ok.json()["design"]
    assert d["source"] == "screenshot" and d["title"] == "Our final living" and d["link"].startswith("https://vv-interio-olive-colour-studio")
    heic = o.post(f"/home2/{sid}/screenshots", data={"room_id": room}, files={"file": ("IMG_1.HEIC", b"\x00\x00\x00\x18ftypheic" + b"0" * 64, "image/heic")})
    assert heic.status_code == 415 and "HEIC photos can't be read here" in heic.json()["error"]["message"]
    big = o.post(f"/home2/{sid}/screenshots", data={"room_id": room}, files={"file": ("big.jpg", os.urandom(25 * 1024 * 1024 + 5), "image/jpeg")})
    assert big.status_code == 413
    assert o.post(f"/home2/{sid}/screenshots", data={"room_id": "nope"}, files={"file": ("s.png", pic("PNG"), "image/png")}).status_code == 400


def test_server_fail_switch_shows_ref(o):
    assert client_for("designer@vvinterio.test").put("/home2/test/fail-switch", json={"fail_save": True}).status_code == 403
    assert o.put("/home2/test/fail-switch", json={"fail_save": True}).status_code == 200
    n0 = db.card1_selections.count_documents({"family_id": A["family"], "kind": "home"})
    r = post(o, meta())
    assert r.status_code == 500 and r.json()["error"]["reference"]
    time.sleep(0.3)
    assert db.error_log.find_one({"refs": r.json()["error"]["reference"]})
    assert db.card1_selections.count_documents({"family_id": A["family"], "kind": "home"}) == n0  # ♥ stays empty
    o.put("/home2/test/fail-switch", json={"fail_save": False})
    assert post(o, meta()).status_code == 200  # Retry after clearing the switch saves


def test_heart_page_and_share_link(o):
    h = o.get(f"/hrt1/{SID}/heart").json()
    kitchen = next(sp for sp in h["rooms"] if sp["name"] == "Kitchen")
    assert kitchen["homes"] and all(x["home"]["link"] and x["state"] == "picked" for x in kitchen["homes"])
    assert not any(x.get("kind") == "home" for sp in h["rooms"] for x in sp["picks"])
    assert any(x["home"]["finishes"] for x in kitchen["homes"])
    sh = o.post(f"/families/{A['family']}/shares", json={"unit_id": A["unit"]}).json()
    import httpx
    p = httpx.get(f"{TS.split('/api/')[0]}/api/public/share/{sh['token']}", timeout=30).json()
    assert p["homes"] and p["homes"][0]["image"]["asset_id"] and "price" not in json.dumps(p).lower()
    m = httpx.get(f"{TS.split('/api/')[0]}/api/public/share/{sh['token']}/media/{p['homes'][0]['image']['asset_id']}", timeout=60)
    assert m.status_code == 200 and m.headers["content-type"].startswith("image/")


def test_summary_confirm_pdf_smoke_with_a_home_heart(o):
    assert o.get(f"/card1/{SID}/hub").status_code == 200
    assert o.get(f"/roomplan/{SID}").status_code == 200
    r = o.post(f"/card1/{SID}/confirm", json={"anyway": True})
    assert r.status_code == 200, r.text[:300]
    v = db.pre5_versions.find_one({"family_id": A["family"]}, sort=[("n", -1)])
    before = len(v.get("pdfs") or [])
    assert o.post(f"/meet3/families/{A['family']}/versions/{v['id']}/pdf").status_code in (200, 202)
    for _ in range(90):
        vv = db.pre5_versions.find_one({"id": v["id"]})
        if len(vv.get("pdfs") or []) > before:
            break
        time.sleep(1)
    assert len(vv["pdfs"]) == before + 1
    rec = vv["pdfs"][-1]
    d = o.get(f"/meet3/families/{A['family']}/versions/{v['id']}/pdf/{rec['rev']}")
    assert d.status_code == 200 and d.content[:4] == b"%PDF"
