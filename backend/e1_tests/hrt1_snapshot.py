"""HRT1 before/after snapshot of older families: sels.*, Summary (review), price/estimate, quotation totals and book pages. Usage: python e1_tests/hrt1_snapshot.py out.json [fid ...]"""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402


def h(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()[:16]


def strip(x):
    """Drop volatile fields (timestamps of the read itself, signed URLs)."""
    if isinstance(x, dict):
        return {k: strip(v) for k, v in x.items() if k not in ("generated_at", "now", "expires_at", "url", "signed_url", "token", "ms")}
    if isinstance(x, list):
        return [strip(v) for v in x]
    return x


def families():
    """3 older families with the richest earlier data (insp_hearts, favourites, swaps, extras) + the uitest BOOK1 / HRT1 fixtures."""
    def score(f):
        return sum(len(v.get("insp_hearts") or {}) + len(v.get("favourites") or []) + len(v.get("swaps") or {}) + len(v.get("extras") or []) for v in (f.get("sels") or {}).values() if isinstance(v, dict))
    old = list(db.projects.find({"kind": "family", "project_scope": {"$exists": False}, "flats.0": {"$exists": True}, "name": {"$not": {"$regex": "^(tscheck|uitest|sdet)"}}}, {"_id": 0, "id": 1, "sels": 1}))
    best = [f["id"] for f in sorted(old, key=lambda f: (-score(f), f["id"]))[:3]]
    return best + sorted(f["id"] for f in db.projects.find({"kind": "family", "name": {"$regex": "^uitest .*(BOOK1|HRT1 Older family)$"}}, {"id": 1}))


def snap(fids):
    o = client_for("owner@vvinterio.test")
    out = {}
    for fid in fids:
        f = db.projects.find_one({"id": fid}, {"_id": 0, "sels": 1, "flats": 1, "name": 1})
        uid = (f.get("flats") or [{}])[0].get("unit_id")
        r = {"name": f["name"], "sels": h(f.get("sels")), "card1": h(sorted((x["key"], x.get("room_id")) for x in db.card1_selections.find({"family_id": fid}, {"_id": 0})))}
        r["summary"] = h(strip(o.get(f"/families/{fid}/review").json()))
        pr = o.get(f"/families/{fid}/price")
        r["price"] = h(strip(pr.json())) if pr.status_code == 200 else pr.status_code
        qs = o.get(f"/families/{fid}/quotations")
        r["quotes"] = [(q.get("number"), q.get("version"), q.get("total") or q.get("grand_total")) for q in (qs.json() if qs.status_code == 200 and isinstance(qs.json(), list) else qs.json().get("items", []) if qs.status_code == 200 else [])]
        bk = o.get(f"/book/families/{fid}", params={"unit_id": uid})
        r["book"] = h(strip(bk.json())) if bk.status_code == 200 else bk.status_code
        r["book_pages"] = len(bk.json().get("pages") or []) if bk.status_code == 200 else None
        out[fid] = r
    return out


if __name__ == "__main__":
    fids = sys.argv[2:] or families()
    json.dump(snap(fids), open(sys.argv[1], "w"), sort_keys=True, indent=1)
    print("saved", sys.argv[1], fids)
