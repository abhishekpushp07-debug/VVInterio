# MBR3 SDET acceptance (read-only; never toggles paid switches, never decides boards)
import httpx
import pytest

from conftest import BASE, client_for
from fm2_helpers import DB

REJ = "MB-014 MB-405 MB-052 MB-127 MB-184 MB-268 MB-314 MB-027 MB-083".split()


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


def test_held_spend(o):
    h = o.get("/mb23/held").json()
    assert h["mbr3"]["phases"]["mbr3"] == {"spent_inr": 856.24, "calls": 139, "images": 139} and h["mbr3"]["cap_inr"] >= 1500  # MBR3 share of the shared cap
    assert h["held"] < 109
    assert not {f["code"] for f in h["failed"]} & {b["code"] for b in DB.boards.find({"mbr3": "rescued"}, {"code": 1})}  # scoped to MBR3: no MBR3 board has a failed render


def test_ai_credits_on_approved_mbr3_boards():
    bs = list(DB.boards.find({"mbr3": "rescued", "mb23_status": "approved"}, {"code": 1, "poster_pool": 1, "poster.slots": 1, "mb23_credits": 1}))
    assert bs  # TST1: live (31 at MBR3; MBR6 held some)
    bad, n = [], 0
    for b in bs:
        ids = set(b.get("poster_pool") or []) | {v.split(":", 1)[1] for v in (b.get("poster") or {}).get("slots", {}).values() if isinstance(v, str) and v.startswith("picture:")}
        ai = set()
        for p in DB.pictures.find({"id": {"$in": list(ids) + [c.get("picture_id") for c in b.get("mb23_credits") or []]}, "kind": "ai"}):
            ai.add(p["id"])
            n += 1
            if (p.get("credit") or {}).get("text") not in ("AI-made picture · VV Interio", "AI-made for VV Interio") or p.get("source") != "AI (Gemini)" or (p.get("licence") or {}).get("label") != "VV-owned (AI-generated)":
                bad.append((b["code"], p["id"]))
        for cr in b.get("mb23_credits") or []:
            if cr.get("source") == "AI (Gemini)" or cr.get("picture_id") in ai:
                n += 1
                if cr.get("name") not in ("AI-made picture · VV Interio", "AI-made for VV Interio") or cr.get("source") != "AI (Gemini)" or cr.get("licence") != "VV-owned (AI-generated)":
                    bad.append((b["code"], cr.get("slot")))
    assert n > 0 and not bad, bad


def test_rejected_hidden_and_meeting_count(o):
    B = {b["code"]: b for b in o.get("/mb23/boards").json()["boards"]}
    assert all(B[c]["mb23_status"] == "rejected" for c in REJ)
    for c in REJ:
        d = DB.boards.find_one({"code": c})
        assert d["mb23_review"]["decision"] == "rejected" and d["mb23_review"]["reason"], c
    p = o.get("/families/efa12c7b5c58/posters").json()["posters"]
    lib = [x["code"] for x in p if x.get("collection") == "Board library"]
    assert {b["code"] for b in DB.boards.find({"mbr3": "rescued", "mb23_status": "approved"}, {"code": 1})} <= set(lib)  # scoped to MBR3: all 31 approved MBR3 boards reach the meeting (total moves with later phases)
    assert not set(lib) & {c for c, b in B.items() if b["mb23_status"] != "approved"}


def test_spend_safety(o):
    assert DB.ai_calls.count_documents({"kind": "mbr3_image"}) == 139  # scoped to MBR3: its own ledger lines (later phases add their own kinds)
    sw = o.get("/paid-ai").json()["switches"]
    assert sw["mbr3"] is False and sw["price_narrative"] is True
    assert not any(v for k, v in sw.items() if k not in ("price_narrative", "hj", "pdf2"))  # hj: the Owner-approved HJ2 collector; pdf2: Owner's PDF-AI switch


def test_rights():
    d = client_for("designer@vvinterio.test")
    assert d.post("/mb23/boards/MB-063/review", json={"decision": "approve"}).status_code == 403
    assert d.patch("/paid-ai", json={"mbr3": True}).status_code == 403
    assert httpx.get(f"{BASE}/mb23/held").status_code == 401
    assert client_for("owner@vvinterio.test").get("/paid-ai").json()["switches"]["mbr3"] is False
