"""COPY1 — Flexible copying (Phase 11). Owner / Designer take everything or a chosen part (spaces → categories → patterns / products, links, plans)
from a flat, model, tower or project into models, towers, projects or independent homes (flats with no model get a private "Home <code>" model).
Link (default): the target item points at the source (link_of) and shows its later edits. Copy: own record, same stored file (asset + sha256) — zero new bytes.
Spaces / categories map by name ignoring case and spaces; conflicts Skip / Replace (archive) / Add alongside. Preview == Apply (one plan function).
Each Apply is a background batch with progress, per-target failures + Retry, Undo for 30 days, audit. Never touches family selections, versions, books or shares."""
import asyncio
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Literal, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

import vv1
from core import AppError, db, now_iso
from pat1 import key
from sim1 import LIVE
from sites import uid

router = APIRouter(prefix="/api/vv/copy", tags=["COPY1 flexible copying"])
REAL = "Veena Vatika"
FIELDS = ("asset_id", "sha", "file", "title", "notes", "name", "w", "d", "h", "material", "finish", "brand", "category", "story", "rooms")  # IND3: category / story / rooms
IND, IND_MAX = "__indesign", 20
LIVEQ = {"deleted_at": None, "archived_at": None}


async def resolve_links(rows):
    """Linked items show their source's current picture and details (REQ-1961). Used by PAT1 / PROD1 readers."""
    ids = {x["link_of"] for x in rows if x.get("link_of")}
    if not ids:
        return rows
    src = {s["id"]: s async for s in db.vv_items.find({"id": {"$in": list(ids)}}, {"_id": 0})}
    return [({**x, **{k: src[x["link_of"]].get(k) for k in FIELDS if k in src[x["link_of"]]}} if x.get("link_of") in src else x) for x in rows]


# ---------- sources ----------
async def source_groups(kind, sid):
    """[{name, key, size, patterns: [doc], categories: [{name, key, allow_several, products: [doc]}]}], links, plans, site_id."""
    if kind == "flat":
        u = await vv1.flat(sid)
        if not u.get("model_id"):
            return [], {}, {}, u["site_id"]
        kind, sid = "model", u["model_id"]
    if kind == "model":
        m = await db.models.find_one({"id": sid, "deleted_at": None}, {"_id": 0})
        if not m:
            raise AppError(404, "Model not found")
        cats = [c async for c in db.vv_categories.find({"owner_kind": "model", "owner_id": sid, **LIVEQ}, {"_id": 0}).sort("order", 1)]
        items = [x async for x in db.vv_items.find({"owner_kind": "model", "owner_id": sid, **LIVEQ}, {"_id": 0}).sort("order", 1)]
        out = []
        for s in sorted(m.get("spaces") or [], key=lambda s: s["order"]):
            out.append({"name": s["name"], "key": key(s["name"]), "size": {k: s.get(k) for k in ("size_l", "size_w", "unit")},
                        "patterns": [x for x in items if x["kind"] == "pattern" and x.get("space_id") == s["id"]],
                        "boards": [x for x in items if x["kind"] == "board" and x.get("space_id") == s["id"]],  # IND4
                        "categories": [{"name": c["name"], "key": c["cat_key"], "allow_several": bool(c.get("allow_several")),
                                        "products": [x for x in items if x["kind"] == "product" and x.get("cat_id") == c["id"]]} for c in cats if c["space_id"] == s["id"]]})
        ind = [x for x in items if x["kind"] == "indesign"]
        out += [{"name": "InDesigns", "key": IND, "size": None, "patterns": ind, "boards": [], "categories": []}] if ind else []
        w = await vv1.walk("model", sid)
        hl = m.get("home_link") and {"link": m["home_link"], "names": {s["id"]: key(s["name"]) for s in m.get("spaces") or []}}  # HOME H4 REQ-3099: the model's own Home link
        return out, {"walk": w and {"url": w.get("url"), "title": w.get("title")}, "gallery": m.get("gallery_url"), "home": hl}, {k: m.get(k) for k in ("plan2d", "plan3d") if m.get(k)}, m["site_id"]
    if kind in ("tower", "project"):
        site = (await vv1.tower(sid))["site_id"] if kind == "tower" else (await vv1.project(sid))["id"]
        cats = [c async for c in db.vv_categories.find({"owner_kind": kind, "owner_id": sid, **LIVEQ}, {"_id": 0}).sort("order", 1)]
        items = [x async for x in db.vv_items.find({"owner_kind": kind, "owner_id": sid, **LIVEQ}, {"_id": 0}).sort("order", 1)]
        keys = list(dict.fromkeys([x["space_key"] for x in items if x["kind"] != "indesign"] + [c["space_key"] for c in cats]))
        ind = [x for x in items if x["kind"] == "indesign"]
        out = [{"name": k.title(), "key": k, "size": None, "patterns": [x for x in items if x["kind"] == "pattern" and x["space_key"] == k], "boards": [],
                "categories": [{"name": c["name"], "key": c["cat_key"], "allow_several": bool(c.get("allow_several")),
                                "products": [x for x in items if x["kind"] == "product" and x.get("cat_id") == c["id"]]} for c in cats if c["space_key"] == k]} for k in keys]
        out += [{"name": "InDesigns", "key": IND, "size": None, "patterns": ind, "boards": [], "categories": []}] if ind else []
        w = await vv1.walk(kind, sid)
        return out, {"walk": w and {"url": w.get("url"), "title": w.get("title")}}, {}, site
    raise AppError(400, "Copy from a flat, model, tower or project")


def choose(groups, pick):
    """'Choose': spaces (keys) → categories (space key/cat key) → item ids; None = everything."""
    if not pick:
        return groups
    sp, cats, ids = set(pick.spaces or []), set(pick.categories or []), set(pick.items or [])
    out = []
    for g in groups:
        whole = g["key"] in sp
        pats = [x for x in g["patterns"] if whole or x["id"] in ids or f"{g['key']}/patterns" in cats]
        bds = [x for x in g.get("boards", []) if whole or x["id"] in ids or f"{g['key']}/boards" in cats]
        cs = [{**c, "products": [x for x in c["products"] if whole or f"{g['key']}/{c['key']}" in cats or x["id"] in ids]} for c in g["categories"]]
        cs = [c for c in cs if c["products"] or whole or f"{g['key']}/{c['key']}" in cats]
        if whole or pats or bds or cs:
            out.append({**g, "patterns": pats, "boards": bds, "categories": cs})
    return out


# ---------- targets ----------
async def target_state(kind, tid, units=None):
    """What the target already has: spaces (key → id), categories ((space key, cat key) → doc), item shas / link sources per (space key[, cat key])."""
    if kind == "home":
        u = await vv1.flat(tid)
        if u.get("model_id"):
            raise AppError(400, f"{u['number']} already has a model — copy into the model")
        return {"kind": kind, "id": tid, "site_id": u["site_id"], "tower_id": u["tower_id"], "label": f"Home {u['number']}", "spaces": {}, "cats": {}, "have": {}, "new_model": True}
    if kind in ("model", "flats"):
        m = await db.models.find_one({"id": tid, "deleted_at": None}, {"_id": 0})
        if not m:
            raise AppError(404, "Model not found")
        n = await db.units.count_documents({"model_id": tid})
        q, site, tower = {"owner_kind": "model", "owner_id": tid}, m["site_id"], m["tower_id"]
        label = f"{vv1.plural(len(units), 'flat')} · {m['name']}" if kind == "flats" else f"{m['name']} · all {vv1.plural(n, 'flat')}"
        spaces = {key(s["name"]): s["id"] for s in m.get("spaces") or []}
        own_home = m.get("home_link")
        if kind == "flats":  # REQ-1957: only what all these flats already see counts as "already there"
            us = set(units)
            sees = lambda d: not (us & set(d.get("hidden_units") or [])) and (not d.get("only_units") or us <= set(d["only_units"]))  # noqa: E731
            cats = {(c["space_key"], c["cat_key"]): c async for c in db.vv_categories.find({**q, **LIVEQ}, {"_id": 0}) if sees(c)}
            have = {}
            async for x in db.vv_items.find({**q, **LIVEQ}, {"_id": 0, "id": 1, "kind": 1, "space_key": 1, "cat_key": 1, "sha": 1, "link_of": 1, "hidden_units": 1, "only_units": 1, "title": 1}):
                if sees(x):
                    have.setdefault((x["space_key"], x.get("cat_key") if x["kind"] == "product" else "boards" if x["kind"] == "board" else "patterns"), []).append(x)
            return {"kind": kind, "id": tid, "units": list(units), "site_id": site, "tower_id": tower, "label": label, "spaces": spaces, "cats": cats, "have": have, "flat_only": True,
                    "ind_base": await ind_base("model", tid, site, tower)}
    else:
        t = await vv1.tower(tid) if kind == "tower" else None
        site, tower = (t["site_id"], tid) if t else ((await vv1.project(tid))["id"], None)
        q, label, spaces = {"owner_kind": kind, "owner_id": tid}, (t or await vv1.project(tid))["name"], None
        own_home = None
    cats = {(c["space_key"], c["cat_key"]): c async for c in db.vv_categories.find({**q, **LIVEQ}, {"_id": 0})}
    have = {}
    async for x in db.vv_items.find({**q, **LIVEQ}, {"_id": 0, "id": 1, "kind": 1, "space_key": 1, "cat_key": 1, "sha": 1, "link_of": 1, "title": 1}):
        have.setdefault((x["space_key"], x.get("cat_key") if x["kind"] == "product" else "boards" if x["kind"] == "board" else "patterns"), []).append(x)
    if spaces is None:
        spaces = {k: None for k in {s for s, _ in cats} | {s for s, _ in have} if k != IND}
    return {"kind": kind, "id": tid, "site_id": site, "tower_id": tower, "label": label, "spaces": spaces, "cats": cats, "have": have, "ind_base": await ind_base(kind, tid, site, tower),
            "home_link": own_home}


async def ind_base(kind, tid, site, tower):
    """IND3: InDesigns the target's flats already see from elsewhere (a model: its tower's + project's; a tower / project: the fullest model below it)."""
    n = lambda q: db.vv_items.count_documents({"kind": "indesign", **LIVEQ, **q})  # noqa: E731
    if kind == "model":
        return await n({"$or": [{"owner_kind": "tower", "owner_id": tower}, {"owner_kind": "project", "owner_id": site}]})
    worst = 0
    async for m in db.models.find({"deleted_at": None, **({"tower_id": tid} if kind == "tower" else {"site_id": tid})}, {"_id": 0, "id": 1, "tower_id": 1}):
        other = {"owner_kind": "project", "owner_id": site} if kind == "tower" else {"owner_kind": "tower", "owner_id": m["tower_id"]}
        worst = max(worst, await n({"$or": [{"owner_kind": "model", "owner_id": m["id"]}, other]}))
    return worst


def plan(groups, t, mapping, conflict, links, plans):
    """One pure plan per target — Preview shows its counts, Apply executes exactly it (Q-1871)."""
    ops = {"spaces": [], "categories": [], "add": [], "replace": [], "skip": [], "links": 0, "plans": 0, "unmatched": [], "limited": []}
    shared = t["kind"] in ("tower", "project")
    for g in groups:
        if g["key"] == IND:
            indesigns(g, t, conflict, ops)
            continue
        sk = mapping.get(g["key"], g["key"])
        if sk == "skip":
            ops["skip"] += [x["id"] for x in g["patterns"] + g.get("boards", [])] + [x["id"] for c in g["categories"] for x in c["products"]]
            continue
        if t.get("flat_only") and sk not in t["spaces"]:  # a space can't be added for some flats of a model only → Skip unless mapped
            if g["key"] not in mapping:
                ops["unmatched"].append({"name": g["name"], "key": g["key"], "default": "skip"})
            ops["skip"] += [x["id"] for x in g["patterns"] + g.get("boards", [])] + [x["id"] for c in g["categories"] for x in c["products"]]
            continue
        if sk == "new" or (not shared and sk not in t["spaces"] and not t.get("new_model")):
            if sk != "new" and g["key"] not in mapping:
                ops["unmatched"].append({"name": g["name"], "key": g["key"], "default": "new"})
            sk = g["key"]
        if not shared and sk not in t["spaces"]:
            ops["spaces"].append({"name": g["name"], "key": sk, "size": g["size"]})
        rows = [("patterns", None, x) for x in g["patterns"]] + [("boards", None, x) for x in g.get("boards", [])] + [(c["key"], c, x) for c in g["categories"] for x in c["products"]]
        board_left = 20 - len(t["have"].get((sk, "boards"), []))  # IND4: 20 boards per space
        for c in g["categories"]:
            if (sk, c["key"]) not in t["cats"] and not any(o["space_key"] == sk and o["cat_key"] == c["key"] for o in ops["categories"]):
                ops["categories"].append({"space_key": sk, "cat_key": c["key"], "name": c["name"], "allow_several": c["allow_several"]})
        for ck, c, x in rows:
            same = [h for h in t["have"].get((sk, ck), []) if (x.get("sha") and h.get("sha") == x["sha"]) or h.get("link_of") == x["id"] or h["id"] == x["id"]]
            if same and conflict == "skip":
                ops["skip"].append(x["id"])
                continue
            if same and conflict == "replace":
                ops["replace"] += [h["id"] for h in same]
                board_left += len(same) if ck == "boards" else 0
            if ck == "boards":
                if board_left <= 0:
                    ops["skip"].append(x["id"])
                    ops["limited"].append(f"{g['name']} · {x.get('title') or 'board'}")
                    continue
                board_left -= 1
            ops["add"].append({"src": x, "space_key": sk, "cat_key": None if ck in ("patterns", "boards") else ck})
    ops["links"] = int(bool(links and (links.get("walk") or links.get("gallery")) and t["kind"] in ("model", "home", "tower", "project")))  # not for a few flats of a model
    ops["plans"] = len(plans) if plans and t["kind"] in ("model", "home") else 0
    hs, cur = (links or {}).get("home"), t.get("home_link")
    ops["home"] = None if not hs or t["kind"] != "model" or t["id"] == hs.get("from") else \
        "add" if not cur else "skip" if conflict == "skip" or (cur.get("url") == hs["link"]["url"] and cur.get("matches") == home_matches(hs, t)) else "replace"  # model → model only
    return ops


def home_matches(hs, t):
    """The source's site space → model space matches, by space name on the target (unmatched stay unmatched)."""
    return {site: t["spaces"].get(hs["names"].get(sp)) if sp else None for site, sp in (hs["link"].get("matches") or {}).items()}


def indesigns(g, t, conflict, ops):
    """IND3: InDesigns copy as a flat-level set — conflict by name (or the same file / link), never past 20 on the target: extras are skipped and listed."""
    have = [h for h in t["have"].get((IND, "patterns"), [])]
    left = IND_MAX - t.get("ind_base", 0) - len(have)
    for x in g["patterns"]:
        same = [h for h in have if (x.get("sha") and h.get("sha") == x["sha"]) or h.get("link_of") == x["id"] or h["id"] == x["id"] or key(h.get("title") or "") == key(x.get("title") or "")]
        if same and conflict == "skip":
            ops["skip"].append(x["id"])
            continue
        if same and conflict == "replace":
            ops["replace"] += [h["id"] for h in same]
            left += len(same)
        if left <= 0:
            ops["skip"].append(x["id"])
            ops["limited"].append(x.get("title") or "InDesign")
            continue
        left -= 1
        ops["add"].append({"src": x, "space_key": IND, "cat_key": None})


def counts(ops):
    return {"spaces": len(ops["spaces"]), "categories": len(ops["categories"]), "patterns": sum(1 for a in ops["add"] if not a["cat_key"] and a["space_key"] != IND and a["src"]["kind"] != "board"),
            "boards": sum(1 for a in ops["add"] if a["src"]["kind"] == "board"),
            "indesigns": sum(1 for a in ops["add"] if a["space_key"] == IND), "limited": len(ops.get("limited") or []),
            "products": sum(1 for a in ops["add"] if a["cat_key"]), "replace": len(ops["replace"]), "skip": len(ops["skip"]), "links": ops["links"], "plans": ops["plans"],
            "home": int(ops.get("home") in ("add", "replace"))}


# ---------- API ----------
class Pick(BaseModel):
    spaces: Optional[List[str]] = None
    categories: Optional[List[str]] = None
    items: Optional[List[str]] = None


class Target(BaseModel):
    kind: Literal["model", "tower", "project", "home", "flat", "flats"]
    id: str
    units: Optional[List[str]] = None


class CopyIn(BaseModel):
    source_kind: Literal["flat", "model", "tower", "project"]
    source_id: str
    pick: Optional[Pick] = Field(None, description="None = Everything")
    links: bool = True
    plans: bool = True
    home: bool = Field(False, description="HOME H4: also copy the model's own Home link + its space matches (model → model)")
    targets: List[Target] = Field(min_length=1, max_length=600)
    mode: Literal["link", "copy"] = "link"
    conflict: Literal["skip", "replace", "alongside"] = "skip"
    mapping: Dict[str, str] = Field(default_factory=dict, description="source space key → target space key | 'new' | 'skip'")
    confirm_text: Optional[str] = None


async def expand(targets):
    """Individually picked flats → flat-level content for just those flats (grouped per model); a flat with no model → an independent home.
    Only an explicit model / tower target reaches every flat on it (REQ-1956)."""
    out, seen, groups = [], set(), {}
    for t in targets:
        if t.kind == "flat":
            u = await vv1.flat(t.id)
            if u.get("model_id"):
                groups.setdefault(u["model_id"], []).append(u["id"])
                continue
            t = Target(kind="home", id=t.id)
        if (t.kind, t.id) not in seen:
            seen.add((t.kind, t.id))
            out.append(t)
    return out + [Target(kind="flats", id=m, units=sorted(set(us))) for m, us in groups.items()]


async def prepare(b):
    groups, links, plans, src_site = await source_groups(b.source_kind, b.source_id)
    groups = choose(groups, b.pick)
    targets = await expand(b.targets)
    states = [await target_state(t.kind, t.id, t.units) for t in targets]
    sites = {s["id"]: s async for s in db.sites.find({"id": {"$in": list({src_site, *[s["site_id"] for s in states]})}}, {"_id": 0, "id": 1, "name": 1, "test_only": 1})}
    if len({bool(s.get("test_only")) for s in sites.values()}) > 1:
        raise AppError(400, "Test and real projects can't be mixed")
    real = any(not s.get("test_only") and s["name"] == REAL for s in sites.values())
    return groups, pick_links(links, b.links, b.home, b.source_id), plans if b.plans else {}, states, real


def pick_links(links, walk, home, source_id):
    out = {k: v for k, v in links.items() if k != "home"} if walk else {}
    return {**out, "home": {**links["home"], "from": source_id}} if home and links.get("home") else out


@router.post("/preview", summary="COPY1: per-target counts to add / replace / skip (spaces, categories, patterns, products, links, plans) and unmatched names")
async def preview(b: CopyIn, user=Depends(vv1.editor)):
    groups, links, plans, states, real = await prepare(b)
    rows = []
    for t in states:
        ops = plan(groups, t, b.mapping, b.conflict, links, plans)
        rows.append({"kind": t["kind"], "id": t["id"], "label": t["label"], "counts": counts(ops), "unmatched": ops["unmatched"], "units": len(t.get("units") or []),
                     "limited": ops["limited"], "home": ops["home"],
                     "spaces": sorted(t["spaces"]) if t["kind"] in ("model", "flats") else []})
    tot = {k: sum(r["counts"][k] for r in rows) for k in rows[0]["counts"]} if rows else {}
    return {"targets": rows, "totals": tot, "needs_confirm": REAL if real else None, "source_spaces": [{"key": g["key"], "name": g["name"]} for g in groups]}


async def apply_one(batch, t, groups, links, plans, b, user):
    st = await target_state(t["kind"], t["id"], t.get("units")) if not t.get("new_model") else t
    ops = plan(groups, st, b["mapping"], b["conflict"], links, plans)
    rec = {"items": [], "cats": [], "spaces": [], "archived": [], "model": None, "walk": None, "plans": None, "gallery_prev": None, "home_prev": None}
    at, shared = now_iso(), st["kind"] in ("tower", "project")
    if st["kind"] == "home":
        u = await vv1.flat(st["id"])
        mid = uid()
        await db.models.insert_one({"id": mid, "site_id": u["site_id"], "tower_id": u["tower_id"], "ref_unit_id": u["id"], "name": f"Home {u['number']}", "flat_type": u.get("flat_type"),
                                    "spaces": [], "walkthrough": None, "gallery_url": None, "plan2d": None, "plan3d": None, "status": "draft", "archived": False, "deleted_at": None,
                                    "private": True, "test_only": bool((await db.sites.find_one({"id": u["site_id"]}, {"test_only": 1}) or {}).get("test_only")),
                                    "created_by": user["name"], "created_at": at, "copy_batch": batch["id"]})
        await db.units.update_one({"id": u["id"]}, {"$set": {"model_id": mid}})
        rec["model"] = {"id": mid, "unit_id": u["id"]}
        st = {**st, "kind": "model", "id": mid}
    owner = {"owner_kind": "model" if st["kind"] == "flats" else st["kind"], "owner_id": st["id"]}
    only = {"only_units": st["units"]} if st["kind"] == "flats" else {}
    spaces = dict(st["spaces"])
    if not shared and ops["spaces"]:
        m = await db.models.find_one({"id": st["id"]}, {"_id": 0, "spaces": 1})
        n0 = len(m.get("spaces") or [])
        new = [{"id": uid(), "name": s["name"], "order": n0 + i, **(s["size"] or {})} for i, s in enumerate(ops["spaces"])]
        await db.models.update_one({"id": st["id"]}, {"$push": {"spaces": {"$each": new}}})
        spaces.update({key(s["name"]): s["id"] for s in new})
        rec["spaces"] = [s["id"] for s in new]
    cats = {k: v["id"] for k, v in st["cats"].items()}
    cdocs = []
    for c in ops["categories"]:
        cid = uid()
        cats[(c["space_key"], c["cat_key"])] = cid
        cdocs.append({"id": cid, **owner, "space_id": None if shared else spaces.get(c["space_key"]), "space_key": c["space_key"], "site_id": st["site_id"], "tower_id": st["tower_id"],
                      "name": c["name"], "cat_key": c["cat_key"], "order": 100 + len(cdocs), "allow_several": c["allow_several"], "archived_at": None, "deleted_at": None,
                      "created_by": user["name"], "created_at": at, "copy_batch": batch["id"], **only})
    if cdocs:
        await db.vv_categories.insert_many(cdocs)
        rec["cats"] = [c["id"] for c in cdocs]
    if ops["replace"]:
        await db.vv_items.update_many({"id": {"$in": ops["replace"]}, "archived_at": None}, {"$set": {"archived_at": at, "archived_by": user["name"], "archived_by_copy": batch["id"]}})
        rec["archived"] = ops["replace"]
    docs = []
    for i, a in enumerate(ops["add"]):
        x = a["src"]
        d = {k: x.get(k) for k in FIELDS} | {"id": uid(), "kind": x["kind"], **owner, "space_id": None if shared else spaces.get(a["space_key"]), "space_key": a["space_key"],
                                             "site_id": st["site_id"], "tower_id": st["tower_id"], "order": 1000 + i, "hidden_units": [], "archived_at": None, "deleted_at": None,
                                             "created_by": user["name"], "created_at": at, "copy_batch": batch["id"], "copied_from": x["id"], **only}
        if b["mode"] == "link":
            d["link_of"] = x.get("link_of") or x["id"]
        if a["cat_key"]:
            d.update(cat_id=cats[(a["space_key"], a["cat_key"])], cat_key=a["cat_key"])
        docs.append(d)
    if docs:
        await db.vv_items.insert_many(docs)  # same asset_id + sha256: no bytes stored (Q-1869)
        rec["items"] = [d["id"] for d in docs]
    if ops["links"]:
        prev = await db.tour_links.find_one({"kind": st["kind"], "target_id": st["id"], "vv1": True}, {"_id": 0})
        rec["walk"] = {"prev": prev, "kind": st["kind"], "target_id": st["id"]}
        if links.get("walk") and links["walk"].get("url"):
            await vv1.save_walk(st["kind"], st["id"], st["site_id"], links["walk"].get("title") or st["label"], links["walk"]["url"], user, st["tower_id"])
        if st["kind"] == "model" and links.get("gallery"):
            g = await db.models.find_one({"id": st["id"]}, {"_id": 0, "gallery_url": 1})
            rec["gallery_prev"] = {"v": (g or {}).get("gallery_url")}
            await db.models.update_one({"id": st["id"]}, {"$set": {"gallery_url": links["gallery"]}})
    if ops["plans"]:
        m = await db.models.find_one({"id": st["id"]}, {"_id": 0, "plan2d": 1, "plan3d": 1})
        rec["plans"] = {k: (m or {}).get(k) for k in plans}
        await db.models.update_one({"id": st["id"]}, {"$set": dict(plans)})  # same stored plan file
    if ops["home"] in ("add", "replace"):  # HOME H4 REQ-3099: same link + its Connected check; matches by space name
        hs = links["home"]
        rec["home_prev"] = {"v": st.get("home_link")}
        await db.models.update_one({"id": st["id"]}, {"$set": {"home_link": {**{k: hs["link"].get(k) for k in ("url", "origin", "check")}, "matches": home_matches(hs, st),
                                                                             "by": user["name"], "at": at, "copy_batch": batch["id"]}}})
    return counts(ops), rec


async def run(bid, b, user, only=None):
    batch = await db.copy_batches.find_one({"id": bid}, {"_id": 0})
    groups, links, plans, _ = await source_groups(b["source_kind"], b["source_id"])
    groups = choose(groups, Pick(**b["pick"]) if b.get("pick") else None)
    links, plans = pick_links(links, b["links"], b.get("home"), b["source_id"]), (plans if b["plans"] else {})
    for t in batch["targets"]:
        if only and t["key"] not in only:
            continue
        try:
            st = await target_state(t["kind"], t["id"], t.get("units"))
            c, rec = await apply_one(batch, st, groups, links, plans, b, user)
            await db.copy_batches.update_one({"id": bid, "targets.key": t["key"]}, {"$set": {"targets.$.status": "done", "targets.$.counts": c, "targets.$.rec": rec, "targets.$.error": None},
                                                                                   "$inc": {"done": 1}})
        except Exception as e:  # noqa: BLE001 — REQ-1959: finish the others, list this one with Retry
            await db.copy_batches.update_one({"id": bid, "targets.key": t["key"]}, {"$set": {"targets.$.status": "failed", "targets.$.error": str(getattr(e, "message", e))[:200]}})
    b2 = await db.copy_batches.find_one({"id": bid}, {"_id": 0, "targets": 1})
    failed = [t for t in b2["targets"] if t["status"] == "failed"]
    await db.copy_batches.update_one({"id": bid}, {"$set": {"status": "failed" if failed else "done", "finished_at": now_iso()}})
    await vv1.log(batch["site_id"], "copy", f"Copy batch: {batch['source_label']} → {len(b2['targets'])} targets ({len(failed)} failed)", user, None, batch_id=bid)


TASKS = set()


@router.post("/apply", summary="COPY1: run the batch in the background (poll GET /batches/{id} for '<done>/<total> targets'); real Veena Vatika needs confirm_text")
async def apply(b: CopyIn, user=Depends(vv1.editor)):
    groups, links, plans, states, real = await prepare(b)
    if real and (b.confirm_text or "").strip() != REAL:
        raise AppError(400, f'Type "{REAL}" to copy into the real project')
    srcl = f"{b.source_kind} {b.source_id}"
    if b.source_kind == "model":
        srcl = (await db.models.find_one({"id": b.source_id}, {"name": 1}) or {}).get("name", srcl)
    bid = uid()
    targets = [{"key": f"{t['kind']}:{t['id']}", "kind": t["kind"], "id": t["id"], "units": t.get("units"), "label": t["label"], "status": "queued", "counts": None, "rec": None, "error": None} for t in states]
    await db.copy_batches.insert_one({"id": bid, "site_id": states[0]["site_id"] if states else None, "by": user["name"], "at": now_iso(), "source_label": srcl,
                                      "undo_until": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(), "status": "running", "done": 0, "total": len(targets),
                                      "targets": targets, "spec": b.model_dump(), "mode": b.mode, "undone_at": None})
    await db.card1_audit.insert_one({"id": uid(), "action": "copy", "by": user["name"], "family_id": None, "key": bid, "title": srcl, "rooms": [t["label"] for t in targets][:20], "at": now_iso()})
    task = asyncio.create_task(run(bid, b.model_dump(), user))
    TASKS.add(task)
    task.add_done_callback(TASKS.discard)
    return await batch_out(bid)


async def batch_out(bid):
    x = await db.copy_batches.find_one({"id": bid}, {"_id": 0, "spec": 0})
    if not x:
        raise AppError(404, "No such batch")
    for t in x["targets"]:
        t.pop("rec", None)
    expired = x["undo_until"] < now_iso()
    tot = {k: sum((t["counts"] or {}).get(k, 0) for t in x["targets"]) for k in ("spaces", "categories", "patterns", "products", "replace", "skip", "links", "plans", "home")}
    return {**x, "totals": tot, "progress": f"{x['done']}/{x['total']} targets", "undo": "undone" if x["undone_at"] else "expired" if expired else "available"}


@router.get("/batches/{bid}", summary="COPY1: a batch — progress, per-target counts, failed targets, Undo state")
async def get_batch(bid: str, user=Depends(vv1.editor)):
    return await batch_out(bid)


@router.get("/history", summary="COPY1: Copy history — who, when, source → targets, counts, mode, Undo state")
async def history(user=Depends(vv1.editor)):
    return {"batches": [await batch_out(x["id"]) async for x in db.copy_batches.find({}, {"_id": 0, "id": 1}).sort("at", -1).limit(50)]}


@router.post("/batches/{bid}/retry", summary="COPY1: run the failed targets again")
async def retry(bid: str, user=Depends(vv1.editor)):
    x = await db.copy_batches.find_one({"id": bid}, {"_id": 0})
    if not x:
        raise AppError(404, "No such batch")
    only = {t["key"] for t in x["targets"] if t["status"] == "failed"}
    await db.copy_batches.update_one({"id": bid}, {"$set": {"status": "running"}})
    await run(bid, x["spec"], user, only)
    return await batch_out(bid)


@router.post("/batches/{bid}/undo", summary="COPY1: Undo within 30 days — removes what was added, restores what was replaced ('Undo expired' after)")
async def undo(bid: str, user=Depends(vv1.editor)):
    x = await db.copy_batches.find_one({"id": bid}, {"_id": 0})
    if not x:
        raise AppError(404, "No such batch")
    if x["undone_at"]:
        raise AppError(409, "Already undone")
    if x["undo_until"] < now_iso():
        raise AppError(410, "Undo expired")
    at = now_iso()
    for t in x["targets"]:
        r = t.get("rec") or {}
        if r.get("items"):
            await db.vv_items.update_many({"id": {"$in": r["items"]}}, {"$set": {"deleted_at": at, "deleted_by": user["name"], "deleted_by_undo": bid}})
        if r.get("archived"):
            await db.vv_items.update_many({"id": {"$in": r["archived"]}, "archived_by_copy": bid}, {"$set": {"archived_at": None, "archived_by": None, "archived_by_copy": None}})
        if r.get("cats"):
            await db.vv_categories.update_many({"id": {"$in": r["cats"]}}, {"$set": {"deleted_at": at}})
        mid = (r.get("model") or {}).get("id") or (t["id"] if t["kind"] == "model" else None)
        if r.get("spaces") and mid:
            await db.models.update_one({"id": mid}, {"$pull": {"spaces": {"id": {"$in": r["spaces"]}}}})
        if r.get("plans") is not None and mid:
            await db.models.update_one({"id": mid}, {"$set": r["plans"]})
        if r.get("home_prev") is not None and mid:  # HOME H4: the target's Home link back exactly as it was (or none)
            await db.models.update_one({"id": mid}, {"$set": {"home_link": r["home_prev"]["v"]}})
        if r.get("gallery_prev") is not None and mid:
            await db.models.update_one({"id": mid}, {"$set": {"gallery_url": r["gallery_prev"]["v"]}})
        if r.get("walk"):  # the walkthrough link goes back to what it was (or away)
            w = r["walk"]
            await db.tour_links.delete_many({"kind": w["kind"], "target_id": w["target_id"], "vv1": True})
            if w.get("prev"):
                await db.tour_links.insert_one(dict(w["prev"]))
        if r.get("model"):
            await db.models.update_one({"id": r["model"]["id"]}, {"$set": {"deleted_at": at}})
            await db.units.update_one({"id": r["model"]["unit_id"], "model_id": r["model"]["id"]}, {"$set": {"model_id": None}})
    await db.copy_batches.update_one({"id": bid}, {"$set": {"undone_at": at, "undone_by": user["name"]}})
    await db.card1_audit.insert_one({"id": uid(), "action": "copy_undo", "by": user["name"], "family_id": None, "key": bid, "title": x["source_label"], "rooms": [], "at": at})
    await vv1.log(x["site_id"], "copy", f"Copy batch undone: {x['source_label']}", user, None, batch_id=bid)
    return await batch_out(bid)


# ---------- Used in + Move up / down ----------
@router.get("/used-in/{iid}", summary="COPY1: where a pattern / product shows — models (tower), towers, flat count; linked copies included")
async def used_in(iid: str, user=Depends(vv1.viewer)):
    x = await db.vv_items.find_one({"id": iid, "deleted_at": None}, {"_id": 0})
    if not x:
        raise AppError(404, "Item not found")
    root = x.get("link_of") or iid
    rows = [r async for r in db.vv_items.find({"$or": [{"id": root}, {"link_of": root}], "deleted_at": None, "archived_at": None}, {"_id": 0, "owner_kind": 1, "owner_id": 1, "tower_id": 1, "site_id": 1, "only_units": 1})]
    models, towers, flats = [], [], set()
    for r in rows:
        if r["owner_kind"] == "model":
            m = await db.models.find_one({"id": r["owner_id"]}, {"_id": 0, "name": 1, "tower_id": 1})
            t = await db.towers.find_one({"id": (m or {}).get("tower_id")}, {"_id": 0, "name": 1})
            if r.get("only_units"):  # a flat-level addition
                models.append(f"{vv1.plural(len(r['only_units']), 'flat')} of {(m or {}).get('name')} ({(t or {}).get('name')})")
                flats |= set(r["only_units"])
                continue
            models.append(f"{(m or {}).get('name')} ({(t or {}).get('name')})")
            flats |= {u["id"] async for u in db.units.find({"model_id": r["owner_id"]}, {"_id": 0, "id": 1})}
        else:
            t = await db.towers.find_one({"id": r["owner_id"]}, {"_id": 0, "name": 1}) if r["owner_kind"] == "tower" else await db.sites.find_one({"id": r["owner_id"]}, {"_id": 0, "name": 1})
            towers.append((t or {}).get("name"))
            q = {"tower_id": r["owner_id"]} if r["owner_kind"] == "tower" else {"site_id": r["owner_id"]}
            flats |= {u["id"] async for u in db.units.find({**q, "model_id": {"$nin": [None, ""]}}, {"_id": 0, "id": 1})}
    parts = models + towers + [vv1.plural(len(flats), "flat")]
    down = []
    if x["owner_kind"] in ("tower", "project"):  # Move down: pin to one model of that tower / project
        q = {"tower_id": x["owner_id"]} if x["owner_kind"] == "tower" else {"site_id": x["owner_id"]}
        down = [{"id": m["id"], "name": m["name"]} async for m in db.models.find({**q, "deleted_at": None, "private": {"$ne": True}}, {"_id": 0, "id": 1, "name": 1})]
    return {"models": models, "shared": towers, "flats": len(flats), "text": "Used in: " + ", ".join(p for p in parts if p), "owner_kind": x["owner_kind"], "move_down": down}


class MoveIn(BaseModel):
    to: Literal["tower", "project", "model"]
    model_id: Optional[str] = None


@router.post("/move/{iid}", summary="COPY1: Move to tower / project (siblings inherit it) or Move down to one model — link-based, Undo via the batch")
async def move(iid: str, b: MoveIn, user=Depends(vv1.editor)):
    x = await db.vv_items.find_one({"id": iid, **LIVEQ}, {"_id": 0})
    if not x:
        raise AppError(404, "Item not found")
    if b.to == "model":
        if not b.model_id:
            raise AppError(400, "Choose a model")
        tgt = Target(kind="model", id=b.model_id)
    else:
        m = await db.models.find_one({"id": x["owner_id"]}, {"_id": 0, "tower_id": 1, "site_id": 1}) if x["owner_kind"] == "model" else None
        tid = (m or x).get("tower_id") if b.to == "tower" else (m or x)["site_id"]
        if not tid:
            raise AppError(400, "This item has no tower")
        tgt = Target(kind=b.to, id=tid)
    src_kind = "model" if x["owner_kind"] == "model" else x["owner_kind"]
    sk = x["space_key"]
    pick = Pick(items=[iid])
    out = await apply(CopyIn(source_kind=src_kind, source_id=x["owner_id"], pick=pick, links=False, plans=False, targets=[tgt], mode="link", conflict="alongside"), user)
    while TASKS:
        await asyncio.sleep(0.05)
    await db.vv_items.update_one({"id": iid}, {"$set": {"archived_at": now_iso(), "archived_by": user["name"], "archived_by_copy": out["id"]}})  # the old place now inherits it
    rec_patch = {"targets.0.rec.archived": [iid]}
    bt = await db.copy_batches.find_one({"id": out["id"]}, {"_id": 0, "targets": 1})
    new_id = ((bt["targets"][0].get("rec") or {}).get("items") or [None])[0]
    if new_id:  # the moved item is itself (not a link to the archived one)
        await db.vv_items.update_one({"id": new_id}, {"$unset": {"link_of": ""}})
    await db.copy_batches.update_one({"id": out["id"]}, {"$set": {**rec_patch, "source_label": f"Move {sk} item → {b.to}"}})
    return await batch_out(out["id"])


@router.get("/targets/{site_id}", summary="COPY1: what a project offers as targets — models (flats), towers, the project, independent homes (flats with no model)")
async def targets(site_id: str, user=Depends(vv1.viewer)):
    s = await vv1.project(site_id)
    tw = {t["id"]: t["name"] async for t in db.towers.find({"site_id": site_id, "deleted_at": None}, {"_id": 0, "id": 1, "name": 1})}
    flats = [u async for u in db.units.find({"site_id": site_id, "tower_id": {"$in": list(tw)}, **LIVE}, {"_id": 0, "id": 1, "number": 1, "tower_id": 1, "model_id": 1})]
    per = {}
    for u in flats:
        per[u.get("model_id")] = per.get(u.get("model_id"), 0) + 1
    models = [{"id": m["id"], "name": m["name"], "tower": tw.get(m["tower_id"]), "flats": per.get(m["id"], 0)}
              async for m in db.models.find({"site_id": site_id, "deleted_at": None, "private": {"$ne": True}}, {"_id": 0, "id": 1, "name": 1, "tower_id": 1})]
    mname = {m["id"]: m["name"] for m in models}
    return {"project": {"id": s["id"], "name": s["name"], "test": bool(s.get("test_only"))}, "models": models,
            "towers": [{"id": k, "name": v, "flats": sum(1 for u in flats if u["tower_id"] == k)} for k, v in tw.items()],
            "homes": [{"id": u["id"], "code": u["number"], "tower": tw.get(u["tower_id"])} for u in flats if not u.get("model_id")][:300],
            "flats": [{"id": u["id"], "code": u["number"], "tower": tw.get(u["tower_id"]), "model": mname.get(u.get("model_id"))} for u in sorted(flats, key=lambda u: (tw.get(u["tower_id"]) or "", u["number"])) if u.get("model_id")][:800],
            "can_edit": user["role"] in ("Owner", "Designer")}


@router.get("/source/{kind}/{sid}", summary="COPY1: the source as a tree for 'Choose' — spaces → categories → patterns / products (ids, names, pictures), with counts")
async def source(kind: Literal["flat", "model", "tower", "project"], sid: str, user=Depends(vv1.editor)):
    groups, links, plans, _ = await source_groups(kind, sid)
    it = lambda x: {"id": x["id"], "name": x.get("name") or x.get("title") or x.get("file") or "", "asset_id": x.get("asset_id")}  # noqa: E731
    return {"spaces": [{"key": g["key"], "name": g["name"], "patterns": [it(x) for x in g["patterns"]], "boards": [it(x) for x in g.get("boards", [])],
                        "categories": [{"key": c["key"], "name": c["name"], "products": [it(x) for x in c["products"]]} for c in g["categories"]]} for g in groups],
            "links": bool(links.get("walk") or links.get("gallery")), "plans": len(plans)}
