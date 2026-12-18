"""Archive tester residue of ONE run namespace into Recently deleted (restorable; nothing hard-deleted). python archive_tscheck.py --ns tscheck-<run> [--dry]"""
import asyncio
import os
import sys

from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from core import db, now_iso  # noqa: E402
from mas1 import NOUN, TYPE_DOCS, archive  # noqa: E402

import re  # noqa: E402

# Only the calling run's own namespace (e.g. --ns tscheck-sim2-ab12), so parallel runs never archive each other's data; --all = every tscheck-* (manual only)
NS = sys.argv[sys.argv.index("--ns") + 1] if "--ns" in sys.argv else ("tscheck" if "--all" in sys.argv else None)
if not NS or not NS.lower().startswith("tscheck"):
    sys.exit("usage: archive_tscheck.py --ns tscheck-<run-id> [--dry]   (or --all for every tscheck-* record; add --book1 to include the BOOK1 fixture)")
# V2.7: the BOOK1 tester fixture (book1_fixture.py: "tscheck-book1 tester …" family, "tscheck book1 …" ideas) is kept by routine sweeps; archive it only with --book1
KEEP = "" if "--book1" in sys.argv or "book1" in NS.lower() else "(?![- ]book1)"
RX = {"$regex": f"^{re.escape(NS)}{KEEP}", "$options": "i"}
WHO = {"name": "Tester cleanup (LG-C)", "role": "Owner"}
DRY = "--dry" in sys.argv


async def arc(kind, coll, doc, label, extra=None, key="id"):
    if not DRY:
        await archive(kind, coll, doc[key], label, doc, extra or {}, WHO)
    return 1


async def main():
    n = {}
    sids = [s["id"] async for s in db.sites.find({"name": RX}, {"id": 1})]
    for kind, coll, label in (("flat", "units", "label"), ("floor", "floors", "label"), ("tower", "towers", "code")):
        n[kind] = 0
        q = {"$or": [{"site_id": {"$in": sids}}, {"label": {"$regex": f"^HOME-{re.escape(NS)}", "$options": "i"}}]} if kind == "flat" else {"site_id": {"$in": sids}}  # CUS1 personal homes
        async for d in db[coll].find(q, {"_id": 0}):
            n[kind] += await arc(kind, coll, d, f"{NOUN.get(kind, '')}{d.get(label)}")
    n["flat_type"] = 0
    async for d in db.layouts.find({"$or": [{"site_id": {"$in": sids}}, {"name": RX}, {"code": RX}]}, {"_id": 0}):
        extra = {c: [x async for x in db[c].find({"layout_id": d["id"]}, {"_id": 0})] for c in TYPE_DOCS}
        n["flat_type"] += await arc("flat_type", "layouts", d, f"Flat type {d.get('name')}", extra)
    n["project"] = 0
    async for d in db.sites.find({"id": {"$in": sids}}, {"_id": 0}):
        n["project"] += await arc("project", "sites", d, d["name"])
    n["item"] = 0
    async for d in db.items.find({"title": RX}, {"_id": 0}):
        n["item"] += await arc("item", "items", d, d["title"], key="key")
    n["board"] = 0
    async for d in db.boards.find({"name": RX}, {"_id": 0}):
        n["board"] += await arc("board", "boards", d, d["name"], key="code")
    eq = {"name": RX, "archived": {"$ne": True}}  # enquiries / leads: same soft archive the lead list uses (restorable)
    n["enquiry"] = await db.enquiries.count_documents(eq)
    if not DRY:
        await db.enquiries.update_many(eq, {"$set": {"archived": True, "archived_at": now_iso(), "archived_reason": "test residue (tscheck)"}})
    q = {"name": RX, "active": {"$ne": False}}
    n["person_revoked"] = await db.users.count_documents(q)
    if not DRY:  # same as People › Revoke: sign-in blocked, restorable from Recently deleted
        ids = [u["id"] async for u in db.users.find(q, {"id": 1})]
        await db.users.update_many({"id": {"$in": ids}}, {"$set": {"active": False, "revoked_at": now_iso(), "revoked_by": WHO["name"]}})
        await db.sessions.update_many({"user_id": {"$in": ids}}, {"$set": {"revoked": True}})
    fq = {"kind": "family", "$or": [{"name": RX}, {"family.name": RX}]}
    n["family_deleted"] = await db.projects.count_documents(fq)
    if not DRY:  # same as Families › Delete: restorable from Recently deleted
        await db.projects.update_many(fq, {"$set": {"kind": "family_deleted", "deleted": {"at": now_iso(), "by": WHO["name"]}}})
    print(("DRY " if DRY else "") + str(n))


asyncio.run(main())
