"""BC2 / MBR6 room-board truth sweep (REQ-1580..1588). No AI here; every board change is logged in `mbr6_changes` and restorable.
  python scripts/mbr6.py flag            R1: pre-flag pictures on approved room boards → mbr6/flagged.json
  python scripts/mbr6.py fix             R3a: replace flagged pictures with reviewed AI photos (same room/level/palette, cap 3) or move the board to Held → mbr6/needs.json; queues renders
  python scripts/mbr6.py cap             R4: pictures on > 3 approved room boards → replace the extra uses with reviewed AI photos (or list them)
  python scripts/mbr6.py unhold          R5: held boards whose needs reviewed AI photos can now meet → recomposed + rendered, still hidden until a tester pass
  python scripts/mbr6.py queue           R2: mbr6/review_queue.json (changed boards first, then every other approved board)
  python scripts/mbr6.py restore CODE    undo the latest logged change of a board (old render stays in storage)"""
import asyncio
import json
import os
import re
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(HERE, ".env"))
import pictures_quality as Q  # noqa: E402
import posters  # noqa: E402
import vibe1_compose as V  # noqa: E402
from core import db  # noqa: E402
from mb23_boards import FOCI  # noqa: E402

OUT = "/app/memory/product/mbr6"
CLASSES = dict(FOCI)
CAP = 3
LIB = {"collection": "Board library", "mb23": True}


def now():
    return datetime.now(timezone.utc).isoformat()


def hexes(b):
    return [r["hex"] for r in b.get("roles") or [] if isinstance(r, dict) and r.get("hex")]


async def shown(b):
    """slot → picture id of what the board's credited render shows."""
    r = await db.poster_renders.find_one({"id": b.get("mb23_credit_render")}, {"_id": 0, "used": 1})
    used = (r or {}).get("used") or {c["slot"]: f"picture:{c['picture_id']}" for c in b.get("mb23_credits") or [] if c.get("picture_id")}
    return {k: v[8:] for k, v in used.items() if v.startswith("picture:")}


async def approved():
    return [b async for b in db.boards.find({**LIB, "mb23_status": "approved"}, {"_id": 0}).sort("code", 1)]


async def usage(boards):
    use = {}
    for b in boards:
        for pid in set((await shown(b)).values()):
            use[pid] = use.get(pid, 0) + 1
    return use


TIER_A = re.compile(r"person|people|\bman\b|woman|child figure|face|figur|bust|statue|idol|deity|doll|plush|teddy|reflect|text|logo|label|brand|title|book|brochure|magazine|"
                    r"\bsign\b|print|photo|portrait|poster|hotel|showroom|office|caf[eé]|shop|product|cut-?out|exterior|villa|chalet|porch|deck|courtyard|warped|void|cgi|render|"
                    r"same scene|near-identical|identical|two (?:wcs?|tvs?|beds)|duplex|stair|wrong room|not a |vignette|close-up|blur|dark|cluttered|newspaper|bottle|"
                    r"ordinary|dated|clutter|crop|awkward|plastic|cabin|lodge|pavilion|glamp|tent|boat|"
                    r"(?:lawn|garden|patio)(?!\s*(?:view|in (?:the )?(?:window )?view|through|below|at eye level))|attic|sloped|feature wall|brick wall|dominat", re.I)
TIER_B = re.compile(r"radiator|heater|schuko|socket|casement|tilt|bay window|sash|tiled|red[- ]roof|roof|low[- ]rise|low floor|palms?|hills?|\bsea\b|mountain|fjord|lake|forest|"
                    r"brick|nordic|scandinavian|european|parisian|english|american|australian|stove|flue|fireplace|chimney|eye level|trees|field|street|loft|period|parquet|cornice", re.I)


def scope_of(reason):
    """REQ-1589: Tier B "foreign home" reasons only → vibe_only; anything Tier A or unclear → all."""
    r = reason or ""
    return "vibe_only" if TIER_B.search(r) and not TIER_A.search(r) else "all"


async def bad_ids():
    """Room boards exclude only `all`-scoped rejections (REQ-1589)."""
    rej = {x["picture_id"]: x.get("reason") or "rejected in VIBE review" async for x in db.vibe_rejects.find({"vibe_id": "*", "scope": {"$ne": "vibe_only"}}, {"_id": 0})}
    async for p in db.pictures.find({"$or": [{"status": "Rejected"}, {"reuse_blocked": {"$exists": True}}]}, {"_id": 0, "id": 1, "status": 1, "reject_reason": 1}):
        rej.setdefault(p["id"], p.get("reject_reason") or ("picture Rejected" if p.get("status") == "Rejected" else "reuse-blocked"))
    return rej


FINE = {"*": r"home office|family room|breakfast bar|bar stools?|bar cart|mini ?bar|wet bar|sign(?:ature)? (?:piece|wall)",  # room-board words that are not flaws
        "Kids room": r"child(?:ren)?'?s?|kids?|baby|nursery|girl'?s?|boy'?s?", "Study": r"office", "Balcony": r"patio|terrace|garden", "Bath": r"spa"}


def word_flaw(p, room=None):
    if V.is_ai(p):
        return None
    import re
    t = V.pic_text(p)
    for k in ("*", room):
        if FINE.get(k):
            t = re.sub(FINE[k], " ", t, flags=re.I)
    for rx, why in ((V.BAD, "commercial/people/text words"), (V.NOT_APARTMENT, "not-an-apartment words"), (V.CGI, "CGI/render words")):  # BC2b: Tier B words (WESTERN_LOFT) are vibe-only
        m = rx.search(t)
        if m:
            return f"{why}: '{m.group(0)}'"
    return None


async def flag():
    boards, rej = await approved(), await bad_ids()
    sf = {x["source_code"] for x in json.load(open("/app/memory/product/vibe2/source_flawed.json"))["pictures"]}
    rows, counts = [], {"known_rejected": 0, "word_filter": 0}
    for b in boards:
        for slot, pid in sorted((await shown(b)).items()):
            p = await db.pictures.find_one({"id": pid}, {"_id": 0, "id": 1, "title": 1, "tags": 1, "materials": 1, "kind": 1, "ai_made": 1})
            why = []
            if pid in rej:
                why.append(f"known rejected: {rej[pid]}")
                counts["known_rejected"] += 1
            blk = next((x["reason"] for x in b.get("mbr6_block") or [] if x["ref"] == f"picture:{pid}"), None)  # BC2c: wrong for this board only
            if blk:
                why.append(f"board block: {blk}")
            w = word_flaw(p or {}, b.get("hero_room"))
            if w:
                why.append(w)
                counts["word_filter"] += 1
            if why:
                rows.append({"board": b["code"], "room": b.get("hero_room"), "level": b.get("level"), "slot": slot, "picture_id": pid, "reasons": why})
    out = {"at": now(), "approved_boards": len(boards), "flagged_pictures": len(rows), "flagged_boards": len({r["board"] for r in rows}), **counts,
           "source_flawed_boards": sorted(sf), "source_flawed_approved": sorted(sf & {b["code"] for b in boards}), "rows": rows}
    json.dump(out, open(f"{OUT}/" + os.environ.get("MBR6_FLAGGED", "flagged.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k not in ("rows", "source_flawed_boards", "source_flawed_approved")} | {"source_flawed_approved": len(out["source_flawed_approved"])}))


async def ai_pool():
    lv = {b["code"]: b.get("level") async for b in db.boards.find(LIB, {"_id": 0, "code": 1, "level": 1})}
    rej = await bad_ids()
    out = []
    async for p in db.pictures.find({"kind": "ai", "status": "Approved", "asset_id": {"$exists": True}}, {"_id": 0, "emb": 0, "phash": 0}):
        if p["id"] in rej:
            continue
        p["levels"] = set(p.get("level_fit") or []) | {lv.get(p.get("mbr3_board")), lv.get(p.get("vibe2_board"))}
        out.append(p)
    return out


def cand(p):
    f = p.get("focal") or {}
    return {"ref": f"picture:{p['id']}", "picture_id": p["id"], "asset_id": p["asset_id"], "w": p["stored"]["w"], "h": p["stored"]["h"], "fx": f.get("x"), "fy": f.get("y"), "source": p.get("source")}


def pick(b, slot_spec, pool, use, taken):
    hx, rc = hexes(b), set(CLASSES.get(b.get("hero_room")) or [])
    best = None
    for p in pool:
        if p["id"] in taken or p.get("room_class") not in rc or b.get("level") not in p["levels"] or use.get(p["id"], 0) >= CAP or not p.get("palette") or not p.get("stored"):
            continue
        d = Q.palette_distance(p["palette"], hx) if hx else 0
        if (d <= posters.PAL_MAX or p.get("vibe2_board") == b["code"]) and posters.fits(cand(p), slot_spec, 0.8) and (best is None or d < best[0]):
            best = (d, p)
    return best and best[1]


DRY = os.environ.get("MBR6_DRY") == "1"


async def change(b, repl, reason_of, kind):
    """repl: slot → new picture id. Pins every picture slot, bumps the version, logs old/new, queues a niced render."""
    p0 = posters.poster_of(b)
    cur = await shown(b)
    slots = {**(b.get("poster") or {}).get("slots", {}), **{s: f"picture:{pid}" for s, pid in cur.items()}, **{s: f"picture:{pid}" for s, pid in repl.items()}}
    pool = [x for x in (b.get("poster_pool") or []) if x not in {cur[s] for s in repl}] + list(repl.values())
    newp = {**(b.get("poster") or {}), "slots": slots, "version": p0["version"] + 1, "updated_at": now(), "updated_by": f"MBR6 {kind}"}
    nb = {**b, "poster": newp, "poster_pool": pool}
    _, got, miss = await posters.assign(nb, posters.poster_of(nb))
    want = {**cur, **repl}
    if miss or any((got.get(s) or {}).get("picture_id") != pid for s, pid in want.items()):
        return False
    if DRY:
        return True
    await db.mbr6_changes.insert_one({"code": b["code"], "kind": kind, "at": now(), "restored": False,
                                      "old": {k: b.get(k) for k in ("poster", "poster_pool", "mb23_credits", "mb23_credit_render", "mb23_status", "hidden", "mb23_hold")},
                                      "changes": [{"slot": s, "old_picture": cur[s], "new_picture": pid, "reason": reason_of(s)} for s, pid in repl.items()]})
    await db.boards.update_one({"code": b["code"]}, {"$set": {"poster": newp, "poster_pool": pool, "mbr6": kind}})
    pp = posters.poster_of(nb)
    jid = f"pj_{b['code']}_v{pp['version']}_{pp['template']}"
    await db.poster_jobs.update_one({"id": jid}, {"$setOnInsert": {"id": jid, "board_code": b["code"], "version": pp["version"], "template": pp["template"], "by": f"MBR6 {kind}",
                                                                   "created_at": now(), "attempts": 0}, "$set": {"state": "queued"}}, upsert=True)
    return True


async def hold(b, needs, kind):
    if DRY:
        return
    await db.mbr6_changes.insert_one({"code": b["code"], "kind": f"held:{kind}", "at": now(), "restored": False,
                                      "old": {k: b.get(k) for k in ("poster", "poster_pool", "mb23_credits", "mb23_credit_render", "mb23_status", "hidden", "mb23_hold")}, "needs": needs})
    await db.boards.update_one({"code": b["code"]}, {"$set": {"mb23_status": "draft", "hidden": True, "mbr6": f"held:{kind}", "mbr6_needs": needs,
                                                              "mb23_hold": "MBR6: flawed pictures with no truthful AI replacement yet — " + "; ".join(f"{n['slot']} ({n['reason'][:60]})" for n in needs)}})


async def fix():
    fl = json.load(open(f"{OUT}/" + os.environ.get("MBR6_FLAGGED", "flagged.json")))
    boards = {b["code"]: b for b in await approved()}
    use, pool = await usage(list(boards.values())), await ai_pool()
    by = {}
    for r in fl["rows"]:
        by.setdefault(r["board"], {})[r["slot"]] = "; ".join(r["reasons"])
    changed, held, needs = [], [], []
    for code, bad in sorted(by.items()):
        b = boards.get(code)
        if not b:
            continue
        spec = {s["id"]: s for s in posters.PT.spec(posters.poster_of(b)["template"])}
        cur = await shown(b)
        repl, miss = {}, []
        for slot in sorted(bad, key=lambda s: s != "hero"):
            p = pick(b, spec[slot], pool, use, set(cur.values()) | set(repl.values()))
            if p:
                repl[slot] = p["id"]
            else:
                miss.append({"board": code, "room": b.get("hero_room"), "level": b.get("level"), "slot": slot, "picture_id": cur[slot], "reason": bad[slot],
                             "palette": hexes(b), "need": f"{spec[slot]['w'] * posters.DPR}×{spec[slot]['h'] * posters.DPR} px"})
        if not miss and await change(b, repl, lambda s: bad[s], "replace"):
            for s, pid in repl.items():
                use[pid] = use.get(pid, 0) + 1
                use[cur[s]] = use.get(cur[s], 1) - 1
            changed.append(code)
            continue
        if not miss:  # the assignment would not hold every pinned picture
            miss = [{"board": code, "room": b.get("hero_room"), "level": b.get("level"), "slot": s, "picture_id": cur[s], "reason": bad[s], "palette": hexes(b), "need": "compose"} for s in bad]
        await hold(b, miss, "flaw")  # REQ-1583: never left live with a known flaw
        held.append(code)
        needs += miss
    if not DRY:
        json.dump({"at": now(), "rows": needs}, open(f"{OUT}/needs.json", "w"), indent=1)
    print(json.dumps({"flagged_boards": len(by), "changed": len(changed), "held": len(held), "needs": len(needs), "changed_codes": changed, "held_codes": held}))


async def cap():
    boards = await approved()
    use, pool = await usage(boards), await ai_pool()
    over = {pid for pid, n in use.items() if n > CAP}
    seen, changed, left = {}, [], []
    for b in boards:  # code order: the first 3 boards keep the picture, later ones swap it
        cur = await shown(b)
        extra = {s: pid for s, pid in cur.items() if pid in over and seen.setdefault(pid, 0) >= CAP}
        for pid in set(cur.values()) & over:
            seen[pid] += 1
        if not extra:
            continue
        spec = {s["id"]: s for s in posters.PT.spec(posters.poster_of(b)["template"])}
        repl = {}
        for s in sorted(extra, key=lambda s: s != "hero"):
            p = pick(b, spec[s], pool, use, set(cur.values()) | set(repl.values()))
            if p:
                repl[s] = p["id"]
            else:
                left.append({"board": b["code"], "slot": s, "picture_id": extra[s], "room": b.get("hero_room"), "level": b.get("level")})
        if repl and await change(b, repl, lambda s: f"variety cap: picture on more than {CAP} approved room boards", "cap"):
            for s, pid in repl.items():
                use[pid] = use.get(pid, 0) + 1
                use[cur[s]] -= 1
            changed.append(b["code"])
    json.dump({"at": now(), "over_cap_pictures": len(over), "changed": changed, "left": left}, open(f"{OUT}/variety.json", "w"), indent=1)
    print(json.dumps({"over_cap_pictures": len(over), "changed": len(changed), "left": len(left)}))


async def unhold():
    """R5 (REQ-1586): held boards (MBR6 flaws + the 11 earlier held) whose needs can now be met by reviewed AI photos are recomposed and rendered, but stay
    hidden drafts until the independent tester passes them."""
    boards = await approved()
    use, pool = await usage(boards), await ai_pool()
    done, still = [], []
    async for b in db.boards.find({**LIB, "mb23_status": "draft", "$or": [{"mbr6": "held:flaw"}, {"mb23_hold": {"$exists": True}, "mbr6": {"$exists": False}}]}, {"_id": 0}):
        p0 = posters.poster_of(b)
        spec = {s["id"]: s for s in posters.PT.spec(p0["template"])}
        _, got, miss = await posters.assign(b, p0)
        cur = {s: v["picture_id"] for s, v in got.items() if v.get("picture_id")}
        want = [n["slot"] for n in b.get("mbr6_needs") or []] + [m["slot"] for m in miss if spec[m["slot"]]["kind"] in ("room", "flatlay")]
        repl = {}
        for s in sorted(set(want), key=lambda s: s != "hero"):
            q = pick(b, spec[s], pool, use, set(cur.values()) | set(repl.values()))
            if q:
                repl[s] = q["id"]
        if set(repl) != set(want) or not want:
            still.append({"board": b["code"], "missing": sorted(set(want) - set(repl))})
            continue
        for s in [m["slot"] for m in miss]:  # empty slots get no "old" picture
            cur.setdefault(s, None)
        b2 = {**b}
        if await change_held(b2, cur, repl):
            for pid in repl.values():
                use[pid] = use.get(pid, 0) + 1
            done.append(b["code"])
    print(json.dumps({"recomposed_for_review": len(done), "codes": done, "still_held": len(still)}))


async def change_held(b, cur, repl):
    slots = {**(b.get("poster") or {}).get("slots", {}), **{s: f"picture:{pid}" for s, pid in cur.items() if pid}, **{s: f"picture:{pid}" for s, pid in repl.items()}}
    p0 = posters.poster_of(b)
    pool = [x for x in (b.get("poster_pool") or []) if x not in {cur.get(s) for s in repl}] + list(repl.values())
    newp = {**(b.get("poster") or {}), "slots": slots, "version": p0["version"] + 1, "updated_at": now(), "updated_by": "MBR6 held recompose"}
    nb = {**b, "poster": newp, "poster_pool": pool}
    _, got, miss = await posters.assign(nb, posters.poster_of(nb))
    if miss or any((got.get(s) or {}).get("picture_id") != pid for s, pid in repl.items()):
        return False
    await db.mbr6_changes.insert_one({"code": b["code"], "kind": "held_done", "at": now(), "restored": False,
                                      "old": {k: b.get(k) for k in ("poster", "poster_pool", "mb23_credits", "mb23_credit_render", "mb23_status", "hidden", "mb23_hold")},
                                      "changes": [{"slot": s, "old_picture": cur.get(s), "new_picture": pid, "reason": "held board need"} for s, pid in repl.items()]})
    await db.boards.update_one({"code": b["code"]}, {"$set": {"poster": newp, "poster_pool": pool, "mbr6": "held_done"}})
    pp = posters.poster_of(nb)
    jid = f"pj_{b['code']}_v{pp['version']}_{pp['template']}"
    await db.poster_jobs.update_one({"id": jid}, {"$setOnInsert": {"id": jid, "board_code": b["code"], "version": pp["version"], "template": pp["template"], "by": "MBR6 held",
                                                                   "created_at": now(), "attempts": 0}, "$set": {"state": "queued"}}, upsert=True)
    return True


async def tierb():
    """BC2b step 2: slots/boards changed or held only for now-`vibe_only` pictures get their original back (logged), unless the cue is dominant
    (dominant reasons are `all` by TIER_A) or the original would break the cap."""
    bad, boards = await bad_ids(), await approved()
    use = await usage(boards)
    words = {}

    async def ok(pid):
        if not pid or pid in bad:
            return False
        if pid not in words:
            words[pid] = word_flaw(await db.pictures.find_one({"id": pid}, {"_id": 0}) or {})
        return not words[pid]
    slots_back, boards_back, decisions = 0, [], []
    for b in boards:
        cur = await shown(b)
        repl = {}
        async for c in db.mbr6_changes.find({"code": b["code"], "kind": {"$in": ["replace", "cap"]}, "restored": False}).sort("at", 1):
            for x in c["changes"]:
                o = x["old_picture"]
                if cur.get(x["slot"]) == x["new_picture"] and await ok(o) and use.get(o, 0) < CAP and o not in cur.values() and o not in repl.values():
                    repl[x["slot"]] = o
        if repl and await change(b, repl, lambda s: "BC2b: original restored — its flaw is Tier B (vibe_only), not dominant on a room board", "restore_tierb"):
            for s_, o in repl.items():
                use[o] = use.get(o, 0) + 1
            slots_back += len(repl)
            decisions.append({"board": b["code"], "restored_slots": repl})
    async for b in db.boards.find({"mbr6": {"$in": ["held:flaw", "held_done"]}}, {"_id": 0}):
        h = await db.mbr6_changes.find_one({"code": b["code"], "kind": "held:flaw", "restored": False})
        if not h or h["old"].get("mb23_status") != "approved" or any(not n.get("picture_id") for n in h["needs"]):
            continue
        if all([await ok(n["picture_id"]) for n in h["needs"]]):
            for _ in range(2 if b["mbr6"] == "held_done" else 1):
                await restore(b["code"])
            await db.boards.update_one({"code": b["code"]}, {"$unset": {"mbr6_review_pending": ""}, "$set": {"mbr6": "restored_tierb"}})
            await db.mbr2_held.delete_one({"code": b["code"], "source": "MBR6"})
            boards_back.append(b["code"])
            decisions.append({"board": b["code"], "restored_from_held": [n["picture_id"] for n in h["needs"]]})
    json.dump({"at": now(), "slots_restored": slots_back, "boards_from_held": boards_back, "decisions": decisions}, open(f"{OUT}/tierb_restore.json", "w"), indent=1)
    print(json.dumps({"changed_boards_slots_restored": slots_back, "changed_boards": sum(1 for d in decisions if "restored_slots" in d), "boards_back_from_held": len(boards_back)}))


async def reclass():
    """BC2b step 1: scope every existing rejection by its recorded reason."""
    from collections import Counter
    c, sample = Counter(), []
    async for x in db.vibe_rejects.find({}, {"_id": 1, "reason": 1, "scope": 1, "round": 1}):
        if x.get("round") in ("iter85", "bc2b") and x.get("scope"):  # set by hand from the tester's two-tier verdict — keep
            c[x["scope"]] += 1
            continue
        sc = scope_of(x.get("reason"))
        if x.get("scope") != sc:
            await db.vibe_rejects.update_one({"_id": x["_id"]}, {"$set": {"scope": sc, "scope_by": "BC2b reclass"}})
        c[sc] += 1
        if sc == "vibe_only" and len(sample) < 30 and x.get("reason") not in [s_["reason"] for s_ in sample]:
            sample.append({"reason": x.get("reason"), "scope": sc})
    json.dump({"at": now(), "counts": dict(c), "rule": "vibe_only = Tier B reason with no Tier A word; unclear → all", "sample_vibe_only": sample},
              open(f"{OUT}/scope_reclass.json", "w"), indent=1)
    print(json.dumps(dict(c)))


async def queue():
    first = {x["code"] async for x in db.mbr6_changes.find({"restored": False, "kind": {"$in": ["replace", "cap", "held_done"]}}, {"code": 1})}
    rows = []
    for b in await approved():
        r = await posters.current_render(b)
        rows.append({"board": b["code"], "room": b.get("hero_room"), "level": b.get("level"), "render_id": (r or {}).get("id"), "changed_in_mbr6": b["code"] in first})
    async for b in db.boards.find({**LIB, "mb23_status": "draft", "mbr6": "held_done"}, {"_id": 0}):  # held boards ready for review (approved only after a tester pass)
        r = await posters.current_render(b)
        rows.append({"board": b["code"], "room": b.get("hero_room"), "level": b.get("level"), "render_id": (r or {}).get("id"), "changed_in_mbr6": True, "held_for_review": True})
    passed = {(c["code"], c["render_id"]) async for c in db.mbr6_checks.find({}, {"_id": 0})}
    for x in rows:  # a tester pass on the current render goes last (not re-queued first); changed boards lead
        x["tester_passed"] = (x["board"], x["render_id"]) in passed
    rows.sort(key=lambda x: (x["tester_passed"], not x["changed_in_mbr6"], x["board"]))
    json.dump({"for": "independent tester whole-board native review (not self-checked)", "at": now(), "changed_first": sum(x["changed_in_mbr6"] for x in rows), "boards": rows},
              open(f"{OUT}/review_queue.json", "w"), indent=1)
    print(json.dumps({"queue": len(rows), "changed_first": sum(x["changed_in_mbr6"] for x in rows), "unrendered": sum(1 for x in rows if not x["render_id"])}))


async def restore(code):
    c = await db.mbr6_changes.find_one({"code": code, "restored": False}, sort=[("at", -1)])
    if not c:
        print(json.dumps({"code": code, "restored": False}))
        return
    o = c["old"]
    await db.boards.update_one({"code": code}, {"$set": {k: v for k, v in o.items() if v is not None}, "$unset": {"mbr6": "", "mbr6_needs": "", **({"mb23_hold": ""} if o.get("mb23_hold") is None else {})}})
    if o.get("mb23_credit_render"):  # the poster list shows the newest render — newer renders of a restored board are marked outdated (kept, reversible)
        cr = await db.poster_renders.find_one({"id": o["mb23_credit_render"]}, {"version": 1})
        if cr: await db.poster_renders.update_many({"board_code": code, "version": {"$gt": cr["version"]}, "outdated": {"$ne": True}}, {"$set": {"outdated": True, "outdated_by": "MBR6 restore"}})
    await db.mbr6_changes.update_one({"_id": c["_id"]}, {"$set": {"restored": True, "restored_at": now()}})
    if __name__ == "__main__" and sys.argv[1] == "restore":
        print(json.dumps({"code": code, "restored": True, "kind": c["kind"], "render": o.get("mb23_credit_render")}))


if __name__ == "__main__":
    cmd = sys.argv[1]
    asyncio.run(restore(sys.argv[2]) if cmd == "restore" else {"flag": flag, "fix": fix, "cap": cap, "queue": queue, "unhold": unhold, "reclass": reclass, "tierb": tierb}[cmd]())
