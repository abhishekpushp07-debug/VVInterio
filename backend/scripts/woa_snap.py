"""Shared WoA part of every phase snapshot (root, DRM1): each card's fingerprint PLUS its title, category, rooms, image key and member aisle,
so a later diff names the field that changed. Used by drm1_audit, note1_audit, vb1_audit / vb1_snap_diff and every future phase audit."""
import hashlib
import json

FIELDS = {"title": "title", "category": "tax", "rooms": "rooms", "image": "hero_asset", "aisle": "family"}


def _h(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()[:16]


async def cards(db):
    """{key: {h, title, category, rooms, image, aisle}} for every WoA card (rank excluded: it is order, not content)."""
    return {d["key"]: {"h": _h(d), **{f: d.get(k) for f, k in FIELDS.items()}} async for d in db.woa_lib1.find({}, {"_id": 0, "rank": 0})}


def diff(old, new):
    """Names what changed: member added / gone, and per changed card which of title / category / rooms / image / aisle moved ('other' = only fields outside these)."""
    if old and isinstance(next(iter(old.values())), str):  # an older hash-only snapshot: counts only
        ch = [k for k in old if k in new and new[k]["h"] != old[k]]
        return {"members_added": len([k for k in new if k not in old]), "gone": [k for k in old if k not in new], "changed": len(ch), "by_field": "not recorded (hash-only snapshot)"}
    by, ch = {}, []
    for k, o in old.items():
        n = new.get(k)
        if n and n["h"] != o["h"]:
            fs = [f for f in FIELDS if n.get(f) != o.get(f)] or ["other"]
            ch.append({"key": k, "fields": fs, **{f: [o.get(f), n.get(f)] for f in fs if f != "other"}})
            for f in fs:
                by[f] = by.get(f, 0) + 1
    return {"members_added": len([k for k in new if k not in old]), "gone": [k for k in old if k not in new], "changed": len(ch), "by_field": by, "rows": ch[:200]}
