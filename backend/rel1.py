"""REL1 — hot-query indexes (REQ-1977), created idempotently at boot; scripts/rel1_indexes.py proves the plans."""
from pymongo import ASCENDING as A

from core import db

INDEXES = {
    "projects": [[("flats.unit_id", A)], [("kind", A)]],  # REL3: Fresh start / family lookups by flat were a collection scan
    "card1_selections": [[("family_id", A), ("unit_id", A)], [("family_id", A), ("key", A)]],
    "card1_audit": [[("family_id", A), ("at", -1)]],
    "card1_undo": [[("id", A)]],
    "pre5_versions": [[("family_id", A), ("unit_id", A), ("n", A)]],
    "vv_items": [[("owner_kind", A), ("owner_id", A), ("kind", A)], [("cat_id", A)], [("space_key", A), ("owner_kind", A)], [("link_of", A)], [("only_units", A)], [("sha", A)], [("site_id", A)]],
    "vv_categories": [[("owner_kind", A), ("owner_id", A), ("space_id", A)]],
    "store_files": [[("env", A), ("created_at", -1)], [("key", A)]],
    "copy_batches": [[("site_id", A), ("at", -1)], [("id", A)], [("at", -1)]],
    "units": [[("model_id", A)], [("tower_id", A)], [("site_id", A), ("tower_id", A)]],
    "models": [[("site_id", A)], [("tower_id", A)]],
    "present_sessions": [[("id", A)], [("family_id", A)]],
    "tv_links": [[("token", A)]],
}


async def ensure_indexes():
    for coll, keys in INDEXES.items():
        for k in keys:
            try:
                await db[coll].create_index(k)
            except Exception:  # noqa: BLE001 — an equivalent (e.g. unique) index already exists
                pass
    await db.present_sessions.create_index("open_key", unique=True, partialFilterExpression={"open_key": {"$exists": True}})  # one open meeting per family
