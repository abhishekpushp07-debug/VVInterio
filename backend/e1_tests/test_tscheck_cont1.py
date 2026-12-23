"""CONT1: display-only hides — keep() rules, audit-first batch + Undo, Home Jewels whole-home drops the CEO-hidden free jewels. 0 AI."""
import json

import cont1
import httpx
from aloop import run
from core import db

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
