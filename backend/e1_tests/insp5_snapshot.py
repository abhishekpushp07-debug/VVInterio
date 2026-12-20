"""INSP5 before/after snapshot: hearts, progress and non-VV Inspiration content (card ids per tab), sizes/order ignored."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402


def cards(d):
    return sorted(c.get("key") or f"{c.get('kind')}-{c.get('id')}" for g in d.get("groups", []) for c in g.get("cards", [])) + sorted(
        c.get("key") or f"{c.get('kind')}-{c.get('id')}" for c in d.get("cards", []))


def snap():
    o = client_for("owner@vvinterio.test")
    out = {}
    fids = db.projects.distinct("id", {"kind": "family", "project_scope": {"$exists": False}})  # non-VV families
    sids = sorted(set(db.card1_selections.distinct("session_id", {"family_id": {"$in": fids}})))[:5]
    for ss in db.present_sessions.find({"id": {"$in": sids}, "unit_id": {"$nin": [None, ""]}}, {"_id": 0, "id": 1}):
        sid = ss["id"]
        r = {"selections": o.get(f"/card1/{sid}/selections").json()}
        r["inspo"] = o.get(f"/card1/{sid}/inspo").json()  # space chips + progress + pattern cards
        for tab in ("pattern", "specific", "inspirational", "woa"):
            d = o.get(f"/card1/{sid}/{tab}" if tab in ("inspirational", "woa") else f"/card1/{sid}/cards/{tab}").json()
            r[tab] = cards(d) if isinstance(d, dict) else d
            if tab in ("inspirational", "woa"):  # rows show their first cards; the full content is every row opened
                full = set()
                for g in d.get("groups", []):
                    full |= set(cards(o.get(f"/card1/{sid}/{tab}", params={"group": g["id"]}).json()))
                r[tab] = sorted(full)
        out[sid] = r
    return out


if __name__ == "__main__":
    json.dump(snap(), open(sys.argv[1], "w"), sort_keys=True, default=str)
    print("saved", sys.argv[1])
