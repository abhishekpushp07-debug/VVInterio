"""BOOK2 SHA-256 snapshot: older families' default book PDFs, frozen selection PDFs, stored VV version PDFs. Usage: python e1_tests/book2_snapshot.py out.json"""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, "/app/backend")
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402


def sha(b):
    return hashlib.sha256(b).hexdigest()


def sha_live(b):
    """A PDF built on request carries its build time + a random /ID (reportlab) — hash it without those, so 'identical' means the same pages."""
    import re
    b = re.sub(rb"/(CreationDate|ModDate) \(D:[^)]*\)", b"", b)
    b = re.sub(rb"/ID\s*\[<[0-9a-fA-F]+><[0-9a-fA-F]+>\]", b"", b)
    b = re.sub(rb"\n% ReportLab generated PDF document -- digest \(opensource\)[^\n]*", b"", b)
    return hashlib.sha256(b).hexdigest()


def snap():
    o = client_for("owner@vvinterio.test")
    out = {"older_books": {}, "frozen": {}, "versions": {}}
    old = [f for f in db.projects.find({"kind": "family", "project_scope": {"$exists": False}, "flats.0": {"$exists": True},
                                        "name": {"$not": {"$regex": "^(tscheck|sdet)"}}}, {"_id": 0, "id": 1, "flats": 1}).sort("id", 1)]
    vv_sites = set(db.sites.distinct("id", {"vv1": True}))
    for f in old:
        uid = f["flats"][0].get("unit_id")
        u = db.units.find_one({"id": uid}, {"site_id": 1}) or {}
        if u.get("site_id") in vv_sites:
            continue
        r = o.get(f"/book/families/{f['id']}/pdf", params={"unit_id": uid}, timeout=120)
        out["older_books"][f["id"]] = sha_live(r.content) if r.status_code == 200 else r.status_code
        if len(out["older_books"]) >= 6:
            break
    n = 0
    for f in db.projects.find({"kind": "family", "sels": {"$exists": True}}, {"_id": 0, "id": 1, "sels": 1}):
        for uid, sel in (f.get("sels") or {}).items():
            for v in (sel or {}).get("versions") or [] if isinstance(sel, dict) else []:
                if n < 8:
                    r = o.get(f"/families/{f['id']}/selections/{v['ref']}/pdf", params={"unit_id": uid}, timeout=120)
                    out["frozen"][f"{f['id']}:{v['ref']}"] = sha(r.content) if r.status_code == 200 else r.status_code
                    n += 1
    from storage import get_object
    for v in db.pre5_versions.find({}, {"_id": 0, "family_id": 1, "unit_id": 1, "n": 1, "pdf_path": 1, "pdf_sha256": 1}):
        data, _ = get_object(v["pdf_path"])
        out["versions"][f"{v['family_id']}:{v['unit_id']}:v{v['n']}"] = {"stored": v.get("pdf_sha256"), "bytes": sha(data)}
    return out


if __name__ == "__main__":
    json.dump(snap(), open(sys.argv[1], "w"), sort_keys=True, indent=1)
    print("saved", sys.argv[1])
