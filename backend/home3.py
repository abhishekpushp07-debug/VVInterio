"""HOME H3: hearted Home designs into Summary, the Confirm freeze and the books. At Confirm each design becomes its own version block
(space, look, story, link, colours, finishes, note) with its OWN picture and swatch copies (REQ-3083); the copies live under the version's
path, so removing or re-hearting later never touches an earlier version (REQ-3091). Versions made before H3 keep their generic picks."""
import uuid

from fastapi.concurrency import run_in_threadpool

from core import db, now_iso


async def fail_switch():
    return bool((await db.settings.find_one({"id": "home3_test"}, {"_id": 0, "fail_freeze": 1}) or {}).get("fail_freeze"))


def _copy_files(a, vid):
    from storage import get_object, put_object
    vs = {}
    for k, x in (a.get("variants") or {}).items():
        if not (x or {}).get("path"):
            continue
        data, mime = get_object(x["path"])
        r = put_object(f"home3/v/{vid}/{a['id']}/{k}.jpg", data, mime or "image/jpeg")
        vs[k] = {**x, "path": r.get("path") or f"home3/v/{vid}/{a['id']}/{k}.jpg"}
    return vs


async def copy_asset(aid, vid, cache):
    """A version's own copy of one picture (all its variants), made once per version."""
    if not aid:
        return None
    if aid in cache:
        return cache[aid]
    a = await db.assets.find_one({"id": aid}, {"_id": 0})
    if not a:
        cache[aid] = None
        return None
    nid = uuid.uuid4().hex[:16]
    doc = {**a, "id": nid, "source": "home3", "source_key": f"home3/{vid}/{aid}", "copy_of": aid, "version_id": vid,
           "variants": await run_in_threadpool(_copy_files, a, vid), "created_at": now_iso()}
    await db.assets.insert_one(dict(doc))
    cache[aid] = nid
    return nid


async def hearted(fid, uid):
    rows = [r async for r in db.card1_selections.find({"family_id": fid, "unit_id": uid, "kind": "home"}, {"_id": 0}).sort("at", 1)]
    import home2
    return rows, await home2.details([r["key"] for r in rows])


async def freeze(fid, uid, vid):
    """→ the version's Home blocks (oldest first). Raises on any failure: pre5._safe records it under `skipped` with a Ref (REQ-3084)."""
    if await fail_switch():
        raise RuntimeError("HOME3 TEST-ONLY freeze-fail switch is on")
    import note2
    rows, hd = await hearted(fid, uid)
    try:
        notes = (await note2.for_book(fid, uid) or {}).get("items") or {}
    except Exception:  # noqa: BLE001 — the notes part reports itself under `skipped`; Home designs still freeze, without notes
        notes = {}
    cache, out = {}, []
    for r in rows:
        d = hd.get(r["key"]) or {}
        fins = []
        for f in d.get("finishes") or []:
            fins.append({k: f.get(k) for k in ("where", "finish", "hex") if f.get(k)} | ({"swatch_asset": await copy_asset(f["swatch_asset"], vid, cache)} if f.get("swatch_asset") else {}))
        out.append({"key": r["key"], "design_id": d.get("id"), "room_id": r.get("room_id"), "room": r.get("room"), "title": r.get("title") or d.get("title") or "Home design",
                    "story": d.get("story") or "", "site_space": d.get("site_space"), "link": d.get("link"), "source": d.get("source"), "colours": d.get("colours") or [], "finishes": fins,
                    "note": notes.get(r["key"]), "picture_asset": await copy_asset(r.get("asset_id"), vid, cache), "from_asset": r.get("asset_id"), "at": r.get("at")})
    return out


def by_room(blocks):
    g = {}
    for b in blocks or []:
        g.setdefault(b.get("room_id"), []).append(b)
    return g


def changes(new, old):
    """REQ-3086: Home designs added / removed / re-noted between two versions (by design)."""
    o = {b["key"]: b for b in old or []}
    n = {b["key"]: b for b in new or []}
    return {"added": [{"title": b["title"], "room": b.get("room")} for k, b in n.items() if k not in o],
            "removed": [{"title": b["title"], "room": b.get("room")} for k, b in o.items() if k not in n],
            "noted": [{"title": b["title"], "room": b.get("room")} for k, b in n.items() if k in o and (b.get("note") or None) != (o[k].get("note") or None)]}
