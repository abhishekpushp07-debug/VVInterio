"""VIBE2 tscheck: counts, credits, AI variety cap, spend ledger, coverage (read-only)."""
import collections

import pymongo
from dotenv import dotenv_values

E = dotenv_values("/app/backend/.env")
DB = pymongo.MongoClient(E["MONGO_URL"])[E["DB_NAME"]]


def _approved(owner):
    r = owner.get("/vibe/boards", params={"limit": 500})
    assert r.status_code == 200, r.text
    return r.json()["items"]


def test_counts_and_renders(owner):
    b = _approved(owner)
    c = collections.Counter(x["level"] for x in b)
    shown = DB.vibe_boards.count_documents({"status": "approved", "poster_checked_at": {"$ne": None},
                                            "$expr": {"$eq": ["$poster_checked_render", "$render.asset_id"]}})  # V2.9: only checked posters
    assert len(b) == shown and b, c
    assert all(x.get("large_url") and x.get("w") == 1400 for x in b)
    r = owner.get("/vibe/boards", params={"limit": 500, "level": "royal"})
    assert r.status_code == 200 and r.json()["count"] == c["royal"]


def _details(owner):
    out = []
    for x in _approved(owner):
        r = owner.get(f"/vibe/boards/{x['id']}")
        assert r.status_code == 200
        out.append(r.json())
    return out


def test_credits_and_variety_cap(owner):
    boards = _details(owner)
    on, lead, missing = collections.Counter(), collections.Counter(), []
    for b in boards:
        ai_here = set()
        for row in b["rows"]:
            for i, p in enumerate(row["pictures"]):
                cr = p.get("credit") or {}
                if not cr.get("name") or not (p.get("licence") or {}).get("label"):
                    missing.append((b["id"], row["room"], p["picture_id"]))
                if p["source"].startswith("AI") or "AI-made" in (cr.get("name") or ""):
                    # VIBE2: "AI-made for VV Interio"; older MBR AI photos: "AI-made picture · VV Interio"
                    assert "AI-made" in cr.get("name", "") and "VV Interio" in cr["name"], cr
                    ai_here.add(p["picture_id"])
                    if i == 0:
                        lead[p["picture_id"]] += 1
        for pid in ai_here:
            on[pid] += 1
    assert not missing, missing[:10]
    assert max(on.values()) <= 6, on.most_common(3)
    assert max(lead.values()) <= 3, lead.most_common(3)


def _spend(kinds):
    return round(sum(d.get("cost_inr", 0) for d in DB.ai_calls.find({"kind": {"$in": kinds}})), 2)


def test_spend_and_switches(owner):
    assert _spend(["vibe2_image"]) == 1496.88 <= 1500  # BC1b batches 7–9 total; hard cap ₹1,500
    assert _spend(["mbr3_image", "mbr4_image", "mbr5_image"]) == 1983.52
    sw = owner.get("/paid-ai").json()["switches"]
    assert not any(sw[k] for k in ("vibe2", "mbr3", "mbr4", "mbr5"))


def test_coverage_needs_more_rooms(owner):
    r = owner.get("/vibe/coverage")
    assert r.status_code == 200
    n = r.json()["needs_more_rooms"]
    assert len(n) == DB.vibe_boards.count_documents({"status": "needs_more_rooms"}) and all(x["missing_rooms"] for x in n)


REJECTED = ["e98bd399b57c", "db6bcd921677", "b9316fc7d4b9", "441d41bc86dc", "dd33bae31c42", "0230a2d901a8", "462435ef3655", "4f341ca664d7"]


def test_rejected_pictures_gone(owner):
    b = owner.get("/vibe/boards", params={"limit": 500}).json()
    b = b.get("boards", b.get("items", b)) if isinstance(b, dict) else b
    hits = []
    for x in b:
        txt = owner.get(f"/vibe/boards/{x['id']}").text
        hits += [(x["id"], p) for p in REJECTED if p in txt]
    assert not hits, hits
