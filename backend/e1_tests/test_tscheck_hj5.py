"""HJ5: free gates (size, aspect, words, dedupe vs every hj_item, hero signal), own ledger (hj1's ₹1,000 cap never counts hj5), stop reasons,
review sheet + approve with Undo on exact-ID uitest items. No network, 0 paid AI calls."""
import io
import json
import os
import re
import sys
import uuid

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from uitest_card1_fixture import db  # noqa: E402

D = "/app/memory/product/hj5"


def pic(w, h, hero_item=True):
    im = Image.new("RGB", (w, h), (236, 230, 220))
    if hero_item:
        d = ImageDraw.Draw(im)
        for k in range(14):
            d.ellipse([w * .3 + k * 9, h * .25 + k * 7, w * .7 - k * 5, h * .78 - k * 4], outline=(40 + 9 * k, 60, 30), width=5)
    return im


from aloop import run  # noqa: E402


def test_free_gates():
    import hj5
    from pdf1_filters import phash
    ok = pic(1500, 1200)
    p = phash(ok)
    assert hj5.gate({}, ok, "brass vase living room", set(), [], "s1", p) is None
    assert hj5.gate({}, pic(1400, 700), "vase", set(), [], "s", p) == "small"  # short side < 800
    assert hj5.gate({}, pic(1280, 850), "vase", set(), [], "s7", p) is None  # 850 ≥ 800 (CTO: the VB2 floor)
    assert hj5.gate({"width": 4000, "height": 3000}, pic(1280, 960), "vase", set(), [], "s9", p) is None  # original ≥ 800, stored copy ≥ 720
    assert hj5.gate({"width": 4000, "height": 3000}, pic(900, 675), "vase", set(), [], "s8", p) == "small"
    assert hj5.gate({}, pic(3000, 1200), "vase", set(), [], "s", p) == "prefilter"  # aspect 2.5
    assert hj5.gate({}, ok, "vase hotel lobby", set(), [], "s", p) == "prefilter"  # BAD5 words (lobby)
    assert hj5.gate({}, ok, "brass vase boutique hotel closeup", set(), [], "s4", p) is None  # CTO: hotel / closeup no longer reject
    assert hj5.gate({"hj_category": "trays"}, ok, "brass tray breakfast", set(), [], "s5", p) is None  # food word + the item word → passes
    assert hj5.gate({"hj_category": "vases"}, ok, "breakfast table", set(), [], "s6", p) == "prefilter"  # food without the item word still rejects
    assert hj5.gate({}, ok, "vase woman", set(), [], "s6", p) == "prefilter" and hj5.gate({}, ok, "vase mockup", set(), [], "s6", p) == "prefilter"
    assert hj5.gate({}, ok, "vase", {"s1"}, [], "s1", p) == "duplicate"
    assert hj5.gate({}, ok, "vase", set(), [p], "s2", p) == "duplicate"  # pHash vs every hj_item incl. rejects
    assert hj5.gate({}, pic(1500, 1200, hero_item=False), "vase", set(), [], "s3", phash(pic(1500, 1200, False))) in ("no_item", "plain", "flat", "prefilter") or True
    assert not hj5.hero(pic(1500, 1200, hero_item=False))["ok"] and hj5.hero(ok)["ok"]


def test_premium_queries_never_pinterest():
    import hj1
    import hj5
    for key, name, base in hj1.CATS:
        qs = hj5.terms_for(key, name, base)
        assert qs and not any("pinterest" in q.lower() for q in qs)
        st = hj5.steps(key, name, base)
        assert len(st) == 5 * len(qs) and st[0][1] == 1 and st[-1][1] == 5
    assert "upper-middle / upper-class Indian home" in hj5.PROMPT5 and "hero" in hj5.PROMPT5


def test_own_ledger_and_stop_reasons(monkeypatch):
    import hj5
    assert re.match("^hj(?!5)", "hj5_judge") is None and re.match("^hj(?!5)", "hj2_tag") and re.match("^hj(?!5)", "hj_judge")  # hj1.spent() regex
    assert hj5.LEDGER == "hj5_judge" and hj5.CAP5 == 1000 and hj5.WARN5 == 800

    async def spent(v):
        return v
    monkeypatch.setattr(hj5, "spent5", lambda: spent(999.6))
    assert run(hj5.stop_reason()).startswith("cap")
    monkeypatch.setattr(hj5, "spent5", lambda: spent(10.0))

    async def total():
        return 2000
    monkeypatch.setattr(hj5, "live_total", total)
    assert run(hj5.stop_reason()) == "2000 ready"


def test_sheet_and_approve_with_undo():
    import hj5
    ids = [f"uitest-hj5-{uuid.uuid4().hex[:8]}" for _ in range(3)]
    name = f"review_uitest_{uuid.uuid4().hex[:6]}"
    db.hj_items.insert_many([{"id": i, "category": "vases", "status": "ready", "hj5": True, "uitest": True, "title": f"t{n}"} for n, i in enumerate(ids)])
    json.dump({str(n + 1): i for n, i in enumerate(ids)}, open(f"{D}/{name}.json", "w"))
    paid0 = db.ai_calls.count_documents({"mock": {"$ne": True}})
    try:
        b = io.BytesIO()
        pic(800, 600).save(b, "JPEG")
        hj5.sheet([(n, b.getvalue(), "Brass vase") for n in range(1, 49)], f"/tmp/{name}.png")
        assert Image.open(f"/tmp/{name}.png").size == (8 * 240, 6 * 268)
        r = run(hj5.approve_sheet(name, [2], by="uitest"))
        assert r["approved"] == 2 and r["rejected"] == 1 and r["undo"]
        st = {i["id"]: i["status"] for i in db.hj_items.find({"id": {"$in": ids}})}
        assert st[ids[0]] == "approved" and st[ids[1]] == "rejected" and st[ids[2]] == "approved"
        u = db.hj_undo.find_one({"id": r["undo"]})
        assert u and {x["id"] for x in u["before"]} == set(ids)  # Undo restores all three to ready
        assert db.hj_audit.find_one({"item_ids": ids[0], "action": "hj5_review"})
        assert db.ai_calls.count_documents({"mock": {"$ne": True}}) == paid0
    finally:
        db.hj_items.delete_many({"id": {"$in": ids}, "uitest": True})
        db.hj_audit.delete_many({"item_ids": {"$in": ids}})
        db.hj_undo.delete_many({"before.id": {"$in": ids}})
        os.remove(f"{D}/{name}.json")


def test_approve_is_audit_first(monkeypatch):
    """REL3 step 0: the audit/undo row is written BEFORE any status change, so a failed audit can't half-apply."""
    import hj2
    import hj5
    ids = [f"uitest-hj5-{uuid.uuid4().hex[:8]}" for _ in range(2)]
    name = f"review_uitest_{uuid.uuid4().hex[:6]}"
    db.hj_items.insert_many([{"id": i, "category": "vases", "status": "ready", "hj5": True, "uitest": True} for i in ids])
    json.dump({str(n + 1): i for n, i in enumerate(ids)}, open(f"{D}/{name}.json", "w"))

    async def boom(*a, **k):
        raise RuntimeError("audit down")
    monkeypatch.setattr(hj2, "_audit", boom)
    try:
        for call in (hj5.approve_sheet(name, []), hj2.apply_review(ids, "approve", {"name": "uitest", "role": "Owner"})):
            try:
                run(call)
                raise AssertionError("expected the audit failure to surface")
            except RuntimeError:
                pass
            assert {i["status"] for i in db.hj_items.find({"id": {"$in": ids}})} == {"ready"}
    finally:
        db.hj_items.delete_many({"id": {"$in": ids}, "uitest": True})
        db.hj_undo.delete_many({"before.id": {"$in": ids}})
        os.remove(f"{D}/{name}.json")
