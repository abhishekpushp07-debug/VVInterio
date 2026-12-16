"""Cycle 7 (iteration 14) edge/regression tests: board undo history, hidden boards, remarks limits, price privacy, narrative fallback, PDF/share security."""
import hashlib
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests")
import pytest
from smoke_api import A, call, login
from p7_fixture import db, fixture, op

SFX = str(int(time.time()) % 100000).zfill(5)


def raw(path, tok=None, headers=None, method="GET"):
    h = {"User-Agent": "vv-smoke/1.0", **({"Authorization": f"Bearer {tok}"} if tok else {}), **(headers or {})}
    try:
        r = urllib.request.urlopen(urllib.request.Request(A + path, method=method, headers=h), timeout=90)
        return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant", "designer", "estimator")}


@pytest.fixture(scope="module")
def fam(tok):
    f = fixture(tok["consultant"], "TEST P7 It14", "91" + SFX + "714")
    yield f
    db.projects.delete_one({"id": f["id"]})


def rooms(tok, fid):
    return {r["room_id"]: r for r in call("GET", f"/families/{fid}/moodboards", token=tok)[1]["rooms"]}


def boards(tok, n=4):
    return [b["code"] for b in call("GET", "/moodboards", token=tok)[1]["boards"][:n]]


# Mood board gallery
def test_gallery_counts_and_filters(tok):
    s, g = call("GET", "/moodboards", token=tok["consultant"])
    assert s == 200 and g["total"] >= 60
    m = call("GET", "/moodboards?level=modern", token=tok["consultant"])[1]
    assert 0 < m["total"] < g["total"] and all("modern" in b["approved_levels"] for b in m["boards"])
    col = g["collections"][0]
    c = call("GET", f"/moodboards?collection={urllib.parse.quote(col)}", token=tok["consultant"])[1]
    assert all(b["collection"] == col for b in c["boards"])
    d = call("GET", f"/moodboards/{g['boards'][0]['code']}", token=tok["consultant"])[1]
    assert len(d["roles"]) == 5 and all(r["hex"].startswith("#") and r["name"] for r in d["roles"])


# Board undo walks history step by step (JRN-260)
def test_board_multi_step_undo(tok, fam):
    t, fid = tok["consultant"], fam["id"]
    rid = next(r for r, x in rooms(t, fid).items() if r != fam["living"])
    anc = call("GET", f"/families/{fid}/moodboards", token=t)[1]["anchor"]
    a, b, c = [x for x in boards(t, 6) if x != anc][:3]
    for code in (a, b, c):
        op(t, fid, {"op": "board_room", "room_id": rid, "value": code})
    assert rooms(t, fid)[rid]["board"]["code"] == c
    op(t, fid, {"op": "board_undo"})
    assert rooms(t, fid)[rid]["board"]["code"] == b
    op(t, fid, {"op": "board_undo"})
    st = rooms(t, fid)[rid]
    assert st["state"] == "Custom" and st["board"]["code"] == a, f"second undo should restore {a}, got {st['state']} {st['board'] and st['board']['code']}"


# Whole-flat assign undo restores every room
def test_board_flat_undo(tok, fam):
    t, fid = tok["consultant"], fam["id"]
    before = {r: (x["state"], x["board"] and x["board"]["code"]) for r, x in rooms(t, fid).items()}
    code = boards(t)[3]
    op(t, fid, {"op": "board_flat", "value": code})
    assert all(x["board"]["code"] == code and x["state"] == "Inherited" for x in rooms(t, fid).values())
    op(t, fid, {"op": "board_undo"})
    after = {r: (x["state"], x["board"] and x["board"]["code"]) for r, x in rooms(t, fid).items()}
    assert after == before
    assert fam["balcony"] not in after


# Mood words on deferred room rejected; compare limit
def test_mood_words_scope_and_compare_limit(tok, fam):
    t, fid = tok["consultant"], fam["id"]
    v = call("GET", f"/families/{fid}/customise", token=t)[1]["version"]
    s, r = call("PATCH", f"/families/{fid}/selection", {"version": v, "op": "mood_words", "room_id": fam["balcony"], "note": "x"}, t)
    assert s == 400
    codes = boards(t)
    for c in codes[:3]:
        op(t, fid, {"op": "board_compare", "value": c, "note": "on"})
    v = call("GET", f"/families/{fid}/customise", token=t)[1]["version"]
    s, r = call("PATCH", f"/families/{fid}/selection", {"version": v, "op": "board_compare", "value": codes[3], "note": "on"}, t)
    assert s == 400 and "Compare up to 3 boards" in str(r)
    for c in codes[:3]:
        op(t, fid, {"op": "board_compare", "value": c, "note": "off"})


# Remarks limit (JRN-277/278)
def test_remarks_limits_and_hindi(tok, fam):
    t, fid = tok["consultant"], fam["id"]
    v = call("GET", f"/families/{fid}/customise", token=t)[1]["version"]
    s, r = call("PATCH", f"/families/{fid}/selection", {"version": v, "op": "remarks", "note": "\n".join(f"l{i}" for i in range(8))}, t)
    assert s == 400 and "Keep remarks to 7 lines" in str(r)
    text = "रसोई में ज़्यादा स्टोरेज\nline2\nline3\nline4\nline5\nline6"
    op(t, fid, {"op": "remarks", "note": text})
    rv = call("GET", f"/families/{fid}/review", token=t)[1]
    assert rv["remarks"] == text


# Price privacy
def test_price_privacy(tok, fam):
    s, p = call("GET", f"/families/{fam['id']}/price", token=tok["consultant"])
    assert s == 200 and p["label"] == "GST extra"
    assert all("band" not in x and "band_meta" not in x for x in p["lines"])
    assert p["total"]["low"] % 100000 == 0 and p["total"]["high"] % 100000 == 0
    for path in ("/bands", "/bands/queue", "/bands/families"):
        assert call("GET", path, token=tok["consultant"])[0] == 403
    assert call("POST", "/bands/classify", {"limit": 1}, tok["consultant"])[0] == 403
    s, o = call("GET", f"/families/{fam['id']}/price", token=tok["owner"])
    assert s == 200 and "band_meta" in o["lines"][0]
    assert not any(x["room_id"] == fam["balcony"] for x in o["lines"])


# Narrative forced failure (JRN-272)
def test_narrative_forced_failure(tok, fam):
    p = call("GET", f"/families/{fam['id']}/price", token=tok["consultant"])[1]
    s, b = raw(f"/families/{fam['id']}/price/narrative", tok["consultant"], {"X-VV-Force-AI-Failure": "1"}, "POST")
    import json
    d = json.loads(b)
    assert s == 200 and d["text"] is None and d["message"] == "Detailed explanation unavailable — numbers are final"
    assert call("GET", f"/families/{fam['id']}/price", token=tok["consultant"])[1]["total"] == p["total"]


# Board admin permissions/validation
def test_board_admin_validation(tok):
    body = {"name": "TEST_Bad", "collection": "Warm neutrals", "roles": [{"hex": "#FFF"}] * 5, "approved_levels": ["modern"]}
    assert call("POST", "/moodboards", body, tok["consultant"])[0] == 403
    assert call("POST", "/moodboards", body, tok["designer"])[0] == 400
    assert call("PATCH", "/moodboards/ZZZ999", {"hidden": True}, tok["designer"])[0] == 404


# Confirm, PDF hash, v2 appendix, share security
def test_confirm_pdf_share_security(tok, fam):
    t, fid = tok["consultant"], fam["id"]
    s, c1 = call("POST", f"/families/{fid}/confirm", {}, t)
    assert s == 200 and c1["ref"].startswith("SEL-2026-") and c1["ref"].endswith("-v1")
    hs = {hashlib.sha256(raw(f"/families/{fid}/selections/{c1['ref']}/pdf", t)[1]).hexdigest() for _ in range(3)}
    assert hs == {c1["pdf_hash"]}
    assert raw(f"/families/{fid}/selections/{c1['ref']}/pdf")[0] in (401, 403)
    assert raw(f"/families/{fid}/selections/SEL-2026-00000-v9/pdf", t)[0] == 404
    import pymupdf
    txt = "".join(p.get_text() for p in pymupdf.open("pdf", raw(f"/families/{fid}/selections/{c1['ref']}/pdf", t)[1])).lower()
    for bad in ("budget", "supplier", "confidence", "staff note"):
        assert bad not in txt, bad
    assert "gst extra" not in txt  # QA1 (stale after PRES4): price-free Selection PDF
    s, sh = call("POST", f"/families/{fid}/selections/{c1['ref']}/share", {}, t)
    assert s == 200 and "/api/public/selection/" in sh["url"]
    tk = sh["url"].rsplit("/", 1)[1]
    st, data = raw(f"/public/selection/{tk}")
    assert st == 200 and hashlib.sha256(data).hexdigest() == c1["pdf_hash"]
    assert raw("/public/selection/bogus-token")[0] == 410
    assert db.outbox.find_one({"channel": "whatsapp", "body": {"$regex": c1["ref"]}})
    # v2
    cz = call("GET", f"/families/{fid}/customise", token=t)[1]
    r = next(r for r in cz["rooms"] if any(not l["retained"] and not l.get("swapped") for l in r["lines"]))
    line = next(l for l in r["lines"] if not l["retained"])
    al = call("GET", f"/families/{fid}/customise/alternatives?room_id={r['room_id']}&slot_id={line['slot_id']}", token=t)[1]
    alt = next(i for i in al["items"] if i["key"] != line["item"]["key"])
    op(t, fid, {"op": "swap", "room_id": r["room_id"], "slot_id": line["slot_id"], "item_key": alt["key"]})
    s, c2 = call("POST", f"/families/{fid}/confirm", {}, t)
    assert s == 200 and c2["ref"].endswith("-v2") and c2["appendix"]
    t2 = "".join(p.get_text() for p in pymupdf.open("pdf", raw(f"/families/{fid}/selections/{c2['ref']}/pdf", t)[1]))
    assert "Changes since the previous version" in t2
    assert hashlib.sha256(raw(f"/families/{fid}/selections/{c1['ref']}/pdf", t)[1]).hexdigest() == c1["pdf_hash"]
    f = call("GET", f"/families/{fid}", token=t)[1]
    assert f["status"] == "Confirmed"
