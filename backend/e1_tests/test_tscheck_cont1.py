"""CONT1: display-only hides — keep() rules, audit-first batch + Undo, Home Jewels whole-home drops the CEO-hidden free jewels. 0 AI."""
import json
import os
import re

from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env"))  # collects without exported env

import cont1  # noqa: E402
import httpx  # noqa: E402
from aloop import run  # noqa: E402
from core import db  # noqa: E402

B = "http://localhost:8001/api"
SID = "5de46e07c8b8"


def test_keep_rules():
    cards = [{"key": "a", "sha": "s1"}, {"key": "b", "sha": "s2"}, {"key": "c", "sha": "s3"}]
    assert [c["key"] for c in cont1.keep(cards, {}, {"a"}, {"s2"})] == ["c"]  # by key and by sha
    assert [c["key"] for c in cont1.keep(cards, {"a": {}}, {"a"}, {"s2"})] == ["a", "c"]  # hearted stays for that family


def test_batch_audit_first_and_undo(tmp_path, monkeypatch):
    monkeypatch.setattr(cont1, "OUT", str(tmp_path))
    json.dump([{"tile": 1, "key": "tscheck:cont1:x", "sha": "tscheck-sha-x", "asset_id": None}], open(tmp_path / "sheet_tscheck_1.json", "w"))

    async def go():
        r = await cont1.apply_sheet("sheet_tscheck_1", [1], by="tscheck")
        a = await db.cont1_audit.find_one({"id": r["undo"]})
        assert a["state"] == "applied" and a["hide"] == ["tscheck:cont1:x"]
        cont1._cache["at"] = 0
        assert "tscheck:cont1:x" in (await cont1.hidden())[0]
        assert (await cont1.undo(r["undo"], "tscheck"))["undone"] == 1
        assert "tscheck:cont1:x" not in (await cont1.hidden())[0]
        await db.cont1_hides.delete_many({"by": "tscheck"})
        await db.cont1_audit.delete_many({"by": "tscheck"})
    run(go())


def test_whole_home_drops_hidden_free_jewels():
    t = httpx.post(f"{B}/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"}, timeout=30).json()["token"]
    d = httpx.get(f"{B}/hj3/{SID}/store", params={"room": "whole"}, headers={"Authorization": f"Bearer {t}"}, timeout=60).json()
    shown = {c["key"] for c in d["items"]}

    async def hidden():
        return [h["key"] async for h in db.cont1_hides.find({"active": True, "key": {"$regex": "^jewel:"}}, {"key": 1})]
    hid = run(hidden())
    assert hid and not (set(hid) & shown) - set(d["hearts"])


def test_ai_concepts_first_in_cont1_categories_both_tabs():
    t = httpx.post(f"{B}/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"}, timeout=30).json()["token"]
    h = {"Authorization": f"Bearer {t}"}
    pal = {}

    async def prompts():
        async for p in db.pictures.find({"cont1": True, "status": "Approved"}, {"id": 1, "prompt": 1}):
            m = re.search(r"[Pp]alette:? ([a-z ]+?)(?:;|,|\.)", p.get("prompt") or "")
            pal[p["id"]] = m and m.group(1).split(" and ")[0]
    run(prompts())
    for tab, gid in (("woa", "c:bedside"), ("woa", "c:bed"), ("inspirational", "c:false ceiling"), ("woa", "c:false ceiling")):
        g = httpx.get(f"{B}/card1/{SID}/{tab}", params={"category": gid, "group": gid}, headers=h, timeout=90).json()
        cards = [c for grp in g["groups"] for c in grp["cards"]]
        idx = [i for i, c in enumerate(cards) if str(c.get("title", "")).startswith("AI concept — VV Interio")]
        assert idx and idx == list(range(len(idx))), (tab, gid, idx[:5])  # the AI block is first and unbroken
        p = [pal.get(c["key"].rsplit(":", 1)[-1]) for c in cards[:len(idx)]]
        same = sum(1 for a, b in zip(p, p[1:]) if a and a == b)
        assert same <= len(idx) // 6, (tab, gid, same)  # interleaved: look-alike palettes rarely touch
