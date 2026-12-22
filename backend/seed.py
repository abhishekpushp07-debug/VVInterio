import csv
import os
import uuid

from pymongo.errors import DuplicateKeyError

import logging

from core import ROLES, db, hash_pw, now_iso, source_path, stable_id
from importers.legacy import build

log = logging.getLogger("vv.seed")

STUDIO_ID = "studio"
SEED_USERS = [
    ("Meera Kapoor", "owner@vvinterio.test", "Owner"),
    ("Rohan Mehta", "consultant@vvinterio.test", "Consultant"),
    ("Ananya Rao", "sales.manager@vvinterio.test", "Consultant"),
    ("Kavya Iyer", "designer@vvinterio.test", "Designer"),
    ("Arjun Nair", "publisher@vvinterio.test", "Publisher"),
    ("Sneha Pillai", "estimator@vvinterio.test", "Estimator"),
    ("Vikram Shah", "finance.maker@vvinterio.test", "Finance maker"),
    ("Priya Desai", "finance.checker@vvinterio.test", "Finance checker"),
    ("Neha Joshi", "frontdesk@vvinterio.test", "Front desk"),
]


async def ensure_indexes():
    await db.users.create_index("email", unique=True)
    await db.users.create_index("id", unique=True)
    await db.sessions.create_index("jti", unique=True)
    await db.items.create_index([("family", 1), ("string_id", 1)], unique=True)
    await db.items.create_index("key", unique=True)
    await db.items.create_index([("family_order", 1), ("family", 1), ("title", 1)])
    await db.assets.create_index("source_key", unique=True)
    await db.assets.create_index("id", unique=True)
    for c in ("packages", "package_revs", "projects", "units", "store_files", "pdf_candidates"):  # REL3: these were found by id with a full scan (57k packages)
        await db[c].create_index("id")
    for c, k in (("projects", "site_id"), ("projects", "flats.project.id"), ("towers", "site_id"), ("layouts", "site_id"), ("spec_items", "site_id"),
                 ("vv_categories", "site_id"), ("pdf_jobs", "site_id"), ("plan_files", "site_id")):  # REL3: Fresh start counts per society
        await db[c].create_index(k)
    await db.poster_jobs.create_index([("board_code", 1), ("created_at", -1)])
    await db.families.create_index("key", unique=True)
    await db.proposed_families.create_index("code", unique=True)
    await db.checklist.create_index("order", unique=True)
    await db.free_refs.create_index("code", unique=True)
    await db.free_models.create_index("code", unique=True)
    await db.boards.create_index("code", unique=True)
    await db.guides.create_index("order", unique=True)
    await db.pockets.create_index("id", unique=True)
    await db.ideas.create_index([("user_id", 1), ("created_at", -1)])
    await db.import_jobs.create_index([("kind", 1), ("created_at", -1)])


OWNER_NAME = "Manishankar"  # the real Owner (plain config, not secret)
OWNER_EMAIL = "mani@vvinterio.com"
SEED_OWNER_EMAIL = "owner@vvinterio.test"
OWNER_MARKER = "owner_identity_v1"


async def owner_identity(d=None, env=None):
    """One-time, idempotent: production renames the seed Owner in place (same id); preview adds the real Owner as an extra Owner.
    Password ONLY from OWNER_LOGIN_PASSWORD (bypasses the 10-character in-app rule); never logged. A marker keeps a later password change."""
    d, env = d if d is not None else db, env if env is not None else os.environ
    pw = env.get("OWNER_LOGIN_PASSWORD")
    if not pw:
        log.warning("OWNER_LOGIN_PASSWORD is not set — owner identity step skipped")
        return "skipped"
    if await d.migrations.find_one({"id": OWNER_MARKER}):
        return "done"
    res = "exists"
    if not await d.users.find_one({"email": OWNER_EMAIL}):
        new = {"name": OWNER_NAME, "first_name": OWNER_NAME.split()[0], "email": OWNER_EMAIL, "password_hash": hash_pw(pw), "test_only": False, "active": True}
        seed_owner = await d.users.find_one({"email": SEED_OWNER_EMAIL, "role": "Owner"}, {"_id": 0, "id": 1})
        preview = env.get("VV_SEED_TEST_ACCOUNTS") == "1" or await d.users.find_one({"test_only": True, "role": {"$ne": "Owner"}}, {"_id": 1})  # preview holds the other test roles
        if not preview and seed_owner:  # production: rename in place — ideas, settings, presets and history stay linked
            await d.users.update_one({"id": seed_owner["id"]}, {"$set": {**new, "renamed_from_seed_at": now_iso()}})
            res = "renamed"
        else:  # preview (tests log in as the seed Owner), or no seed Owner at all
            try:
                await d.users.insert_one({**new, "id": str(uuid.uuid4()), "role": "Owner", "branch": "Main showroom", "sales_manager": False, "created_at": now_iso()})
            except DuplicateKeyError:
                pass
            res = "added"
    try:
        await d.migrations.insert_one({"id": OWNER_MARKER, "result": res, "at": now_iso()})
    except DuplicateKeyError:
        pass
    log.info("owner identity step: %s", res)
    return res


async def seed():
    await ensure_indexes()
    pw = os.environ.get("SEED_STAFF_PASSWORD")
    if not pw:
        log.warning("SEED_STAFF_PASSWORD is not set — no seed accounts created")
    test_accounts = os.environ.get("VV_SEED_TEST_ACCOUNTS") == "1"
    import fresh1
    fresh = await fresh1.blocked()  # FRESH1: after a Fresh start no demo/test account comes back on restart
    renamed = not test_accounts and await db.migrations.find_one({"id": OWNER_MARKER})  # production: the seed Owner became Manishankar — never re-create it
    for name, email, role in SEED_USERS if pw else []:
        assert role in ROLES
        if role != "Owner" and (not test_accounts or fresh):
            continue
        if role == "Owner" and renamed:
            continue
        if not await db.users.find_one({"email": email}):
            # upsert on the unique email: two replicas booting together create the account once
            try:
                await db.users.update_one({"email": email}, {"$setOnInsert": {"id": str(uuid.uuid4()), "name": name, "first_name": name.split()[0], "email": email,
                                       "role": role, "branch": "Main showroom", "active": True, "test_only": True, "sales_manager": email.startswith("sales.manager@"),
                                       "password_hash": hash_pw(pw), "created_at": now_iso()}}, upsert=True)
            except DuplicateKeyError:
                pass
    await owner_identity()  # after the seed Owner exists (production renames it in place)
    await db.studio.update_one({"id": STUDIO_ID}, {"$setOnInsert": {
        "id": STUDIO_ID, "name": "VV Interio Test Studio", "test_only": True, "timezone": "Asia/Kolkata",
        "branches": ["Main showroom"], "business_hours": {"open": "10:00", "close": "19:00", "days": "Monday to Saturday"},
        "issuer": {"legal_name": "VV Interio Test Studio (fictional)", "gstin": "", "address": "", "email": "", "phone": ""},
        "updated_at": now_iso(), "updated_by": None}}, upsert=True)
    b = build()
    for m in b.get("moodBoards", []):
        await db.boards.update_one({"code": m["code"]}, {"$setOnInsert": {
            "id": stable_id("board", m["code"]), "code": m["code"], "name": m["name"], "collection": m["collection"],
            "roles": [{"role": r, "hex": h} for r, h in m["roles"].items()], "material_direction": m["materialDirection"],
            "status": m["status"]}}, upsert=True)
    for i, g in enumerate(b.get("roomGuides", [])):
        await db.guides.update_one({"order": i}, {"$setOnInsert": {
            "id": stable_id("guide", i), "order": i, "area": g["area"], "question": g["question"],
            "instructions": g["instructions"], "proposed_families": g["proposedFamilies"],
            "coordination": g.get("coordination"), "test": g.get("test")}}, upsert=True)
    await db.categories.create_index("id", unique=True)
    await db.families.update_one({"key": "studio"}, {"$setOnInsert": {"id": stable_id("family", "studio"), "key": "studio", "name": "Studio designs",
                                                                      "origin": "studio", "order": 1000, "aliases": ["Design studio"]}}, upsert=True)
    if not await db.tree_meta.find_one({"id": "legacy_seeded"}):
        async for f in db.families.find({"key": {"$ne": "studio"}}, {"_id": 0}):
            await db.categories.update_one({"legacy_family": f["key"]}, {"$setOnInsert": {
                "id": stable_id("category", f["key"])[:12], "key": f["key"], "name": f["name"], "parent_id": None, "aliases": f.get("aliases", []),
                "icon": None, "choice_type": "Single choice", "segment": "Home", "supply": "Configurable", "units": ["Piece"],
                "depends_on": [], "excludes": [], "placements": [], "order": f.get("order", 0), "fields": [], "fields_version": 1,
                "field_history": [], "legacy_family": f["key"], "merged_into": None, "alias_ids": [], "retired": False, "created_at": now_iso()}}, upsert=True)
        if await db.categories.count_documents({"legacy_family": {"$ne": None}}) >= 47:
            await db.tree_meta.update_one({"id": "legacy_seeded"}, {"$setOnInsert": {"id": "legacy_seeded"}}, upsert=True)
    ledger = source_path("pocket_ledger_800.csv")
    if await db.pockets.count_documents({}) < 800 and ledger:
        phases = {p["code"]: p for p in b.get("pocketPlan", [])}
        with open(ledger, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                code = row["id"].split(".")[0]
                await db.pockets.update_one({"id": row["id"]}, {"$setOnInsert": {
                    "id": row["id"], "phase_code": code, "phase_number": int(code[1:]), "phase": row["phase"],
                    "phase_name": phases.get(code, {}).get("name", row["phase"].title()), "area": row["area"],
                    "title": row["title"], "pass": row["pass"], "page": int(row["page"]), "status": "Pending",
                    "note": None, "history": [], "updated_at": None}}, upsert=True)


async def seed_plan_v4():
    path = source_path("plan_v4_ledger.csv")
    if not path:
        log.warning("plan_v4_ledger.csv not found — v4 ledger seeding skipped")
        return
    with open(path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        n = int(r["phase_no"])
        st = r["status"].strip() or "Pending"
        note = "Built + independently tested, cycles 1–4" if st == "Verified" else ("Current work (Phase 4B)" if st == "Active" else None)
        await db.pockets_v4.update_one({"id": r["id"]}, {"$setOnInsert": {
            "id": r["id"], "phase_code": f"V{n:02d}", "phase_number": n, "phase_name": r["phase"], "phase": r["phase"].upper(), "title": r["pocket"], "pass": "",
            "pdf_ref": r["pdf_ref"], "area": "MASTER PLAN V4", "status": st, "note": note, "updated_at": now_iso(), "updated_by": "import"}}, upsert=True)
    for r in rows:
        await db.pockets_v4.update_one({"id": r["id"], "phase_name": {"$ne": r["phase"]}}, {"$set": {"phase_name": r["phase"], "phase": r["phase"].upper()}})
