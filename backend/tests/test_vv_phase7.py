import hashlib
import json
import math
import time
import urllib.request
from decimal import ROUND_HALF_UP, Decimal

import sys
sys.path.insert(0, "/app/backend")
import pymupdf
import pytest
from smoke_api import A, call, login
from p7_fixture import db, fixture, op

SFX = str(int(time.time()) % 100000).zfill(5)


def raw(path, tok=None, headers=None, method="GET"):
    h = {"User-Agent": "vv-smoke/1.0", **({"Authorization": f"Bearer {tok}"} if tok else {}), **(headers or {})}
    try:
        r = urllib.request.urlopen(urllib.request.Request(A + path, method=method, headers=h), timeout=60)
        return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant", "designer", "estimator", "publisher")}


@pytest.fixture(scope="module")
def fam(tok):
    f = fixture(tok["consultant"], "TEST P7 Fx", "91" + SFX + "701")
    yield f
    db.projects.delete_one({"id": f["id"]})


def hand(fid, unit_id, tok):
    """Independent re-computation of the engine formula from raw documents."""
    from societies import AREA_TYPES
    defaults = {a[0]: a[3] for a in AREA_TYPES}
    f = db.projects.find_one({"id": fid})
    sel = f["sels"][unit_id]
    rev = db.package_revs.find_one({"id": sel["chosen"]["rev_id"]})
    bands = db.price_bands.find_one(sort=[("version", -1)])["bands"]
    rooms = {r["room_id"]: r for fl in call("GET", f"/families/{fid}", token=tok)[1]["flats"] if fl["unit_id"] == unit_id for r in fl["rooms"]}
    def price(key, qty, fac):
        it = db.items.find_one({"key": key})
        b = db.item_bands.find_one({"item_key": key})
        rng = bands[it["family"]][b["level"] if b else rev["theme"]]
        return [int((Decimal(rng[k]) * qty * fac).quantize(Decimal("1"), rounding=ROUND_HALF_UP)) for k in ("low", "high")]
    tot = [0, 0]
    scaled = {"wardrobes", "loftwardrobes", "kitchenrun", "falseceiling", "media", "display", "builtinbench", "banquette", "smartstorage", "pantry", "shoe"}
    for r in rev["rooms"]:
        fr = rooms.get(r["room_id"])
        if not fr or fr.get("scope", "in") != "in":
            continue
        d = defaults.get(fr.get("area_type"))
        L, W = fr["L"], fr["W"]
        f0 = max(Decimal("0.85"), min(Decimal("1.25"), (Decimal(L) * Decimal(W) / (Decimal(d[0]) * Decimal(d[1]))).sqrt())).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) if d else Decimal("1.00")
        for s in r["slots"]:
            inc = (s.get("included") or {}).get("item_key")
            if not inc or s.get("empty_extra"):
                continue
            ret = fr.get("retained", "")
            toks = [t.rstrip("s") for t in __import__("re").findall(r"[a-z]{3,}", ret.lower())]
            if toks and any(t in (s["name"] + " " + " ".join(s.get("families", []))).lower() for t in toks):
                continue
            sw = sel["swaps"].get(f"{r['room_id']}:{s['id']}")
            fac = f0 if set(s.get("families", [])) & scaled else Decimal("1.00")
            p = price(sw["item_key"] if sw else inc, Decimal(s.get("count") or 1), fac)
            tot = [tot[0] + p[0], tot[1] + p[1]]
        for e in sel["extras"].get(r["room_id"], []):
            p = price(e["item_key"], Decimal(1), Decimal("1.00"))
            tot = [tot[0] + p[0], tot[1] + p[1]]
    return tot


def test_price_matches_hand_calculation(tok, fam):
    s, p = call("GET", f"/families/{fam['id']}/price", token=tok["consultant"])
    assert s == 200 and p["label"] == "GST extra" and p["total"]["low"] % 100000 == 0
    # QA1 (stale after PRES3 finishing touches): touch lines are priced by their own tests; the hand formula covers the look's slots + extras
    tl = [sum(x["amount"][k] for x in p["lines"] if x["kind"] == "touch") for k in ("low", "high")]
    assert [p["subtotal"]["low"] - tl[0], p["subtotal"]["high"] - tl[1]] == hand(fam["id"], fam["unit_id"], tok["consultant"])
    assert all(x["room"] != "Balcony" for x in p["lines"])
    ret = [x for x in p["lines"] if x["kind"] == "retained"]
    assert ret and all(x["amount"] == {"low": 0, "high": 0} for x in ret)
    sw = [x for x in p["lines"] if x["kind"] == "swap"]
    assert len(sw) == 2 and all(x["change"]["low"] == x["amount"]["low"] - x["base"]["low"] for x in sw)
    assert any(x["kind"] == "extra" for x in p["lines"]) and sum(v["low"] for v in p["by_room"].values()) == p["subtotal"]["low"]
    assert "band_meta" not in json.dumps(p) and "confidence" not in json.dumps(p) and p["rate_book_version"]
    pe = call("GET", f"/families/{fam['id']}/price", token=tok["estimator"])[1]
    assert "band_meta" in pe["lines"][0] and "source" in pe["lines"][0]["band_meta"]


def test_price_speed_after_swap(tok, fam):
    times = []
    for _ in range(5):
        t = time.monotonic()
        assert call("GET", f"/families/{fam['id']}/price", token=tok["consultant"])[0] == 200
        times.append(time.monotonic() - t)
    assert max(times) < 0.8 * 3 and sorted(times)[2] < 0.8


def test_narrative_forced_failure_and_validation(tok, fam):
    s, b = raw(f"/families/{fam['id']}/price/narrative", tok["consultant"], {"X-VV-Force-AI-Failure": "1"}, "POST")
    r = json.loads(b)
    assert s == 200 and r["source"] == "engine" and r["message"] == "Detailed explanation unavailable — numbers are final" and "GST extra" in r["summary"]


def test_band_cached_override_locks(tok):
    key = db.items.find_one({"key": {"$nin": db.item_bands.distinct("item_key")}, "status": {"$ne": "draft"}})["key"]
    db.item_bands.insert_one({"item_key": key, "level": "modern", "confidence": 0.4, "reason": "test", "source": "ai", "locked": False, "review": True, "at": "2026-12-12T00:00:00+00:00", "by": "test"})
    n = db.ai_calls.count_documents({"ref": key})
    s, r = call("POST", f"/bands/items/{key}/classify", token=tok["estimator"])
    assert s == 200 and r["ai_called"] is False and db.ai_calls.count_documents({"ref": key}) == n
    assert any(x["item_key"] == key for x in call("GET", "/bands/queue", token=tok["estimator"])[1]["items"])
    assert call("PATCH", f"/bands/items/{key}", {"level": "royal"}, tok["estimator"])[1]["locked"] is True
    assert not any(x["item_key"] == key for x in call("GET", "/bands/queue", token=tok["estimator"])[1]["items"])
    assert db.band_audit.find_one({"item_key": key})["to"] == "royal"
    assert call("GET", "/bands", token=tok["consultant"])[0] == 403
    b = call("GET", "/bands", token=tok["estimator"])[1]
    assert b["reviewed"] is False and b["bands"]["sofas"]["royal"]["low"] > b["bands"]["sofas"]["minimal"]["low"]


def test_moodboards_flow_and_tv_privacy(tok, fam):
    fid = fam["id"]
    g = call("GET", "/moodboards", token=tok["consultant"])[1]
    assert g["total"] >= 60 and len(set(g["collections"]) - {"Board library"}) == 6
    assert call("GET", "/moodboards?collection=Water and sky".replace(" ", "%20"), token=tok["consultant"])[1]["total"] == 10
    d = call("GET", f"/moodboards/{g['boards'][0]['code']}", token=tok["consultant"])[1]
    assert len(d["roles"]) == 5 and all(r["name"] and r["hex"] for r in d["roles"]) and d["swatches"] and d["material_direction"]
    fb = call("GET", f"/families/{fid}/moodboards", token=tok["consultant"])[1]
    assert all(r["state"] == "Inherited" and r["board"]["code"] == fb["anchor"] for r in fb["rooms"]) and all(r["room_id"] != fam["balcony"] for r in fb["rooms"])
    mbr = fb["rooms"][0]["room_id"]
    op(tok["consultant"], fid, {"op": "board_room", "room_id": mbr, "value": g["boards"][5]["code"]})
    op(tok["consultant"], fid, {"op": "mood_words", "room_id": mbr, "note": "calm, warm, linen"})
    op(tok["consultant"], fid, {"op": "board_flat", "value": g["boards"][7]["code"]})
    op(tok["consultant"], fid, {"op": "board_undo"})
    fb = call("GET", f"/families/{fid}/moodboards", token=tok["consultant"])[1]
    m = next(r for r in fb["rooms"] if r["room_id"] == mbr)
    assert m["state"] == "Custom" and m["board"]["code"] == g["boards"][5]["code"] and m["mood_words"] == "calm, warm, linen" and len(m["history"]) >= 3
    assert all(r["state"] == "Inherited" for r in fb["rooms"] if r["room_id"] != mbr)
    for code in [b["code"] for b in g["boards"][:3]]:
        op(tok["consultant"], fid, {"op": "board_compare", "value": code, "note": "on"})
    v = call("GET", f"/families/{fid}/moodboards", token=tok["consultant"])[1]["version"]
    s, e = call("PATCH", f"/families/{fid}/selection", {"version": v, "op": "board_compare", "value": g["boards"][4]["code"], "note": "on"}, tok["consultant"])
    assert s == 400 and e["error"]["message"] == "Compare up to 3 boards"
    sw = d["swatches"][:2]
    for x in sw:
        op(tok["consultant"], fid, {"op": "sample_add", "value": x["code"]})
    assert len(call("GET", f"/families/{fid}/moodboards", token=tok["consultant"])[1]["samples"]) == 2
    tl = call("GET", f"/families/{fid}", token=tok["consultant"])[1]["timeline"]
    assert any(t["text"].startswith("Mood board ") and "→" in t["text"] for t in tl)
    p = call("POST", f"/families/{fid}/present", token=tok["consultant"])[1]
    t = call("POST", "/public/tv/claim", {"code": call("POST", f"/present/{p['id']}/tv", token=tok["consultant"])[1]["code"]})[1]["token"]
    call("PATCH", f"/present/{p['id']}", {"chapter": "moodboards", "focus": {"board": g["boards"][5]["code"]}}, tok["consultant"])
    st = call("GET", f"/public/tv/state?token={t}")[1]
    assert st["moodboards"]["board"]["code"] == g["boards"][5]["code"] and "calm, warm" not in json.dumps(st) and "mood_words" not in json.dumps(st)
    call("POST", f"/present/{p['id']}/end", token=tok["consultant"])


def test_board_admin_hide_keeps_family(tok, fam):
    fid = fam["id"]
    fb = call("GET", f"/families/{fid}/moodboards", token=tok["consultant"])[1]
    code = fb["rooms"][0]["board"]["code"]
    assert call("PATCH", f"/moodboards/{code}", {"hidden": True}, tok["consultant"])[0] == 403
    try:
        assert call("PATCH", f"/moodboards/{code}", {"hidden": True}, tok["designer"])[0] == 200
        assert code not in [b["code"] for b in call("GET", "/moodboards", token=tok["consultant"])[1]["boards"]]
        assert call("GET", f"/families/{fid}/moodboards", token=tok["consultant"])[1]["rooms"][0]["board"]["code"] == code
    finally:
        call("PATCH", f"/moodboards/{code}", {"hidden": False}, tok["designer"])
    nb = call("POST", "/moodboards", {"name": "TEST Board", "collection": "Water and sky", "roles": [{"hex": "#AABBCC"}] * 5, "approved_levels": ["modern"]}, tok["designer"])[1]
    assert nb["code"] in [b["code"] for b in call("GET", "/moodboards?level=modern", token=tok["consultant"])[1]["boards"]]
    assert nb["code"] not in [b["code"] for b in call("GET", "/moodboards?level=minimal", token=tok["consultant"])[1]["boards"]]
    db.boards.delete_one({"code": nb["code"]})


def test_review_confirm_pdf_versions_share(tok, fam):
    fid, C = fam["id"], tok["consultant"]
    v = call("GET", f"/families/{fid}/review", token=C)[1]["version"]
    s, e = call("PATCH", f"/families/{fid}/selection", {"version": v, "op": "remarks", "note": "\n".join(["x"] * 8)}, C)
    assert s == 400 and e["error"]["message"] == "Keep remarks to 7 lines"
    op(C, fid, {"op": "remarks", "note": "one\nरसोई में ज़्यादा स्टोरेज\nthree\nfour\nfive\nsix"})
    call("PATCH", f"/families/{fid}", {"budget_band": "₹99–77 lakh SECRETBUDGET"}, C)
    op(C, fid, {"op": "note", "style_id": "minimal-1", "note": "SECRETSTAFFNOTE"})
    t = time.monotonic()
    s, c1 = call("POST", f"/families/{fid}/confirm", token=C)
    assert s == 200 and c1["ref"].endswith("-v1") and c1["ref"].startswith("SEL-2026-") and c1["next_step"] == "Next step: book site measurement" and time.monotonic() - t < 15
    f = call("GET", f"/families/{fid}", token=C)[1]
    assert f["status"] == "Confirmed" and any(c1["ref"] in x["text"] for x in f["timeline"])
    hs = set()
    for _ in range(3):
        s, data = raw(f"/families/{fid}/selections/{c1['ref']}/pdf", C)
        hs.add(hashlib.sha256(data).hexdigest())
    assert s == 200 and hs == {c1["pdf_hash"]}
    doc = pymupdf.open("pdf", data)
    text = "".join(p.get_text() for p in doc)
    assert doc[0].rect.width == pytest.approx(595.28, abs=1) and "GST extra" not in text and c1["ref"] in text  # QA1 (stale after PRES4): price-free Selection PDF
    assert sum(1 for ch in text if "\u0900" <= ch <= "\u097f") >= 10 and any("Devanagari" in f[3] for p in doc for f in p.get_fonts())
    for bad in ("SECRETBUDGET", "SECRETSTAFFNOTE", "supplier", "confidence", "budget", "rev_id", "package_id"):
        assert bad.lower() not in text.lower(), bad
    cz = call("GET", f"/families/{fid}/customise", token=C)[1]
    r, sw = fam["swaps"][0][0], fam["swaps"][0][1]
    op(C, fid, {"op": "restore", "room_id": r, "slot_id": sw})
    s, c2 = call("POST", f"/families/{fid}/confirm", token=C)
    assert c2["ref"].endswith("-v2") and c2["appendix"] and any("→" in x for x in c2["appendix"])
    assert hashlib.sha256(raw(f"/families/{fid}/selections/{c1['ref']}/pdf", C)[1]).hexdigest() == c1["pdf_hash"]
    assert "Changes since the previous version" in "".join(p.get_text() for p in pymupdf.open("pdf", raw(f"/families/{fid}/selections/{c2['ref']}/pdf", C)[1]))
    sh = call("POST", f"/families/{fid}/selections/{c1['ref']}/share", token=C)[1]
    s, pub = raw(sh["url"].split("/api", 1)[1])
    assert s == 200 and hashlib.sha256(pub).hexdigest() == c1["pdf_hash"]
    assert db.outbox.find_one({"channel": "whatsapp", "body": sh["whatsapp_text"]})


def test_empty_remarks_ruled_lines(tok):
    C = tok["consultant"]
    f = fixture(C, "TEST P7 Empty", "90" + SFX + "702", swaps=0, extra=False)
    try:
        c1 = call("POST", f"/families/{f['id']}/confirm", token=C)[1]
        doc = pymupdf.open("pdf", raw(f"/families/{f['id']}/selections/{c1['ref']}/pdf", C)[1])
        last = doc[doc.page_count - 1]
        assert "Remarks" in last.get_text() and len([d for d in last.get_drawings() if d["rect"].height < 2 and d["rect"].width > 300]) >= 7
    finally:
        db.projects.delete_one({"id": f["id"]})


@pytest.mark.skipif(__import__("os").environ.get("VV_ALLOW_PAID_TESTS") != "1", reason="PAID live AI call (Universal Key) — set VV_ALLOW_PAID_TESTS=1 to run")
def test_narrative_real_ai_only_engine_amounts(tok, fam):
    import re
    p = call("GET", f"/families/{fam['id']}/price", token=tok["consultant"])[1]

    def rup(v):
        s = str(v // 100)
        if len(s) > 3:
            s = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", s[:-3]) + "," + s[-3:]
        return "₹" + s
    ok = {rup(abs(x[k])) for d in [p["total"], p["change"], *p["by_room"].values(), *[l["amount"] for l in p["lines"]], *[l["change"] for l in p["lines"]]] for x in [d] for k in ("low", "high")}
    titles = {l["item"] for l in p["lines"]} | {l["style_item"] for l in p["lines"] if l["style_item"]}
    shown = 0
    for _ in range(3):
        db.narratives.delete_many({})
        r = call("POST", f"/families/{fam['id']}/price/narrative", token=tok["consultant"])[1]
        if r["source"] == "ai":
            shown += 1
            assert set(re.findall(r"₹\s?\d[\d,]*\d|₹\s?\d", r["text"])) <= ok
            assert not any(t.lower() in r["text"].lower() for t in db.items.distinct("title") if len(t) > 6 and t not in titles)
        else:
            assert r["summary"]
    assert db.ai_calls.count_documents({"kind": "narrative", "ref": fam["id"]}) >= 3


def test_narrative_complete_sentences_rule():
    from selprice import complete
    assert not complete("Your estimate comes to ₹7,78,000–₹14,04,000. The Kitchen")
    assert not complete("One. Two.")
    assert not complete("One. Two. Three. Four. Five.")
    assert complete("Total is ₹7,78,000–₹14,04,000. Kitchen leads. Keep the style bed to save.")
    assert not any(not complete(x["text"]) for x in db.narratives.find({"ok": True}))


@pytest.mark.skipif(__import__("os").environ.get("VV_ALLOW_PAID_TESTS") != "1", reason="PAID live AI call (Universal Key) — set VV_ALLOW_PAID_TESTS=1 to run")
def test_override_locks_and_classify_skips_locked_test_only_items(tok):
    import time as _t
    base = db.items.find_one({"key": "sofas:2"}, {"_id": 0})
    keys = ["testp7:lock-a", "testp7:lock-b"]
    for k in keys:
        db.items.delete_one({"key": k})
        db.item_bands.delete_one({"item_key": k})
        db.items.insert_one({**base, "key": k, "string_id": k, "title": f"TEST P7 Sofa {k[-1]}", "test_only": True})
    try:
        o = call("PATCH", f"/bands/items/{keys[0]}", {"level": "royal", "reason": "TEST override"}, tok["estimator"])[1]
        assert o["locked"] and o["source"] == "override" and db.band_audit.find_one({"item_key": keys[0], "to": "royal"})
        j = call("POST", "/bands/classify", {"limit": 5, "keys": keys}, tok["estimator"])[1]
        assert j["total"] == 1 and j["skipped_banded_or_locked"] == 1
        for _ in range(45):
            s = call("GET", f"/bands/jobs/{j['id']}", token=tok["estimator"])[1]
            if s["status"] != "Running":
                break
            _t.sleep(1)
        assert s["status"] == "Finished" and s["done"] == 1
        assert db.item_bands.find_one({"item_key": keys[0]})["source"] == "override" and not db.ai_calls.find_one({"ref": keys[0]})
        assert db.item_bands.find_one({"item_key": keys[1]})["source"] == "ai"
    finally:
        for k in keys:
            db.items.delete_one({"key": k})
            db.item_bands.delete_one({"item_key": k})


def test_share_uses_public_base_url(tok, fam):
    import os
    from dotenv import load_dotenv
    load_dotenv("/app/backend/.env")
    c = call("POST", f"/families/{fam['id']}/confirm", token=tok["consultant"])[1]
    sh = call("POST", f"/families/{fam['id']}/selections/{c['ref']}/share", token=tok["consultant"])[1]
    assert sh["url"].startswith(os.environ["PUBLIC_BASE_URL"] + "/api/public/selection/") and "localhost" not in sh["url"]
