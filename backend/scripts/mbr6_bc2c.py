"""BC2c: tester r2a–r2g (iterations 86–92) on room boards.
  checks  → store a room-board review pass (db.mbr6_checks) for every 'pass' on the board's current render
  apply   → Tier A + dominant Tier B → `all` rejections; wrong-room pictures and product cards → per-board block (boards.mbr6_block)
  cards   → boards whose product card is blocked get the next card of their own (logged as kind 'card'), or Held
  needs   → rebuild mbr6/needs.json from every Held board's mbr6_needs
  queue   → mbr6/review_queue.json: only boards changed or never passed, with their CURRENT render id"""
import asyncio
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mbr6 as M  # noqa: E402
import posters  # noqa: E402

db, OUT, now = M.db, M.OUT, M.now
BY = "tester iteration_86–92"


def tester_rows():
    rows = []
    for f in sorted(glob.glob(f"{OUT}/review_tester_r2*.json")):
        d = json.load(open(f))
        rows += d["boards"] if isinstance(d, dict) else d
    return rows


async def current_render(b):
    """Approved board: the credited render. Held draft: the newest live render of its current poster (what the tester must see)."""
    if b.get("mb23_status") == "approved" and b.get("mb23_credit_render"):
        return b["mb23_credit_render"]
    r = [x async for x in db.poster_renders.find({"board_code": b["code"], "asset_id": {"$ne": None}, "outdated": {"$ne": True}}, {"_id": 0, "id": 1}).sort("version", -1).limit(1)]
    return r[0]["id"] if r else None


async def checks():
    n, skipped = 0, []
    for r in tester_rows():
        if r["verdict"] != "pass":
            continue
        b = await db.boards.find_one({"code": r["board"]}, {"_id": 0})
        if b and r["render_id"] == await current_render(b):
            await db.mbr6_checks.update_one({"code": r["board"], "render_id": r["render_id"]}, {"$set": {"code": r["board"], "render_id": r["render_id"], "by": BY, "at": now(),
                                                                                                        "notes": r.get("notes") or []}}, upsert=True)
            n += 1
        else:
            skipped.append(r["board"])
    print(json.dumps({"checks": n, "pass_not_current": skipped, "total_checks": await db.mbr6_checks.count_documents({})}))


def ref_of(pid):
    s = str(pid).replace("asset:", "asset ").strip()
    return f"asset:{s.split()[-1]}" if s.startswith("asset") or "-" in s else f"picture:{s}"


async def apply():
    rej, blocks = 0, 0
    for r in tester_rows():
        for x in r.get("flaws") or []:
            ref, why = ref_of(x["picture_id"]), f"{x.get('tier')}: {x.get('reason')}"
            if ref.startswith("asset:") or "wrong room" in (x.get("reason") or ""):  # product card / picture of another room: wrong only on this board
                await db.boards.update_one({"code": r["board"], "mbr6_block.ref": {"$ne": ref}}, {"$push": {"mbr6_block": {"ref": ref, "reason": why, "by": BY, "at": now()}}})
                blocks += 1
                continue
            pid = ref[8:]
            # Tier A and dominant Tier B both leave room boards: scope `all` (vibe posters exclude every rejection anyway); `tier` keeps which it was
            await db.vibe_rejects.update_one({"vibe_id": "*", "picture_id": pid},
                                             {"$set": {"scope": "all", "tier": x.get("tier"), "reason": f"{why} ({r['board']} {x.get('slot')})", "round": "bc2c", "by": BY, "at": now()},
                                              "$setOnInsert": {"vibe_id": "*", "picture_id": pid}}, upsert=True)
            rej += 1
    print(json.dumps({"rejections_applied": rej, "board_blocks": blocks, "rejected_pictures": await db.vibe_rejects.count_documents({"round": "bc2c"}),
                      "boards_with_blocks": await db.boards.count_documents({"mbr6_block": {"$exists": True}})}))


async def cards():
    done, held = [], []
    async for b in db.boards.find({**M.LIB, "mb23_status": "approved", "mbr6_block.ref": {"$regex": "^asset:"}}, {"_id": 0}):
        r = await db.poster_renders.find_one({"id": b.get("mb23_credit_render")}, {"_id": 0, "used": 1})
        blocked = {x["ref"]: x["reason"] for x in b["mbr6_block"]}
        hit = {s: ref for s, ref in ((r or {}).get("used") or {}).items() if ref in blocked}
        if not hit:
            continue
        slots = {s: v for s, v in (b.get("poster") or {}).get("slots", {}).items() if v not in blocked}
        nb = {**b, "poster": {**(b.get("poster") or {}), "slots": slots}}
        again = await db.mbr6_changes.find_one({"code": b["code"], "kind": "card", "restored": False})
        if again or await M.change(nb, {}, lambda s: "", "card"):
            c = [x async for x in db.mbr6_changes.find({"code": b["code"], "kind": "card", "restored": False}, {"_id": 1}).sort("at", -1).limit(1)][0]
            await db.mbr6_changes.update_one({"_id": c["_id"]}, {"$set": {**({} if again else {"old.poster": b.get("poster")}), "changes": [
                {"slot": s, "old_picture": ref, "new_picture": "next own product card", "reason": blocked[ref]} for s, ref in hit.items()]}})
            done.append(b["code"])
        else:
            await M.hold(b, [{"board": b["code"], "room": b.get("hero_room"), "level": b.get("level"), "slot": s, "picture_id": ref, "reason": blocked[ref], "palette": M.hexes(b),
                              "need": "product card of this room"} for s, ref in hit.items()], "card")
            held.append(b["code"])
    print(json.dumps({"cards_swapped": done, "held": held}))


async def held():
    """Every Held board: slots showing an `all`-rejected / board-blocked / word-flawed picture, open needs and empty slots → reviewed AI photo (cap ≤3).
    All filled → recomposed draft for the tester (held_done); else Held for flaws with exact slot needs. Product cards are never AI-filled."""
    bad, pool = await M.bad_ids(), await M.ai_pool()
    use = await M.usage(await M.approved())
    done, still = [], []
    async for b in db.boards.find({**M.LIB, "mb23_status": "draft", "$or": [{"mbr6": {"$regex": "^held"}}, {"mb23_hold": {"$exists": True}}]}, {"_id": 0}).sort("code", 1):
        p0 = posters.poster_of(b)
        spec = {x["id"]: x for x in posters.PT.spec(p0["template"])}
        _, got, miss = await posters.assign(b, p0)
        cur = {sl: v["picture_id"] for sl, v in got.items() if v.get("picture_id")}
        blocked = {x["ref"]: x["reason"] for x in b.get("mbr6_block") or []}
        why = {}
        for sl, pid in cur.items():
            w = f"known rejected: {bad[pid]}" if pid in bad else M.word_flaw(await db.pictures.find_one({"id": pid}, {"_id": 0}) or {}, b.get("hero_room"))
            if w:
                why[sl] = w
        for n in b.get("mbr6_needs") or []:
            if spec.get(n["slot"], {}).get("kind") in ("room", "flatlay") and (n["slot"] not in cur or n.get("picture_id") == cur.get(n["slot"])):
                why.setdefault(n["slot"], n["reason"])
        for m in miss:
            why.setdefault(m["slot"], "empty slot")
        repl, need = {}, []
        for sl in sorted(why, key=lambda x: x != "hero"):
            q = None
            if spec[sl]["kind"] in ("room", "flatlay"):
                own = next((p for p in pool if p.get("mbr6b_need") == f"{b['code']}:{sl}" and p["id"] not in repl.values() and use.get(p["id"], 0) < M.CAP
                            and posters.fits(M.cand(p), spec[sl], 0.8)), None)  # BC2c: the portrait / square photo made for this slot first
                q = own or M.pick(b, spec[sl], [p for p in pool if not p.get("mbr6b_need") or p["mbr6b_need"].startswith(b["code"] + ":")], use, set(cur.values()) | set(repl.values()))
            if q:
                repl[sl] = q["id"]
            else:
                need.append({"board": b["code"], "room": b.get("hero_room"), "level": b.get("level"), "slot": sl, "kind": spec[sl]["kind"], "picture_id": cur.get(sl),
                             "reason": why[sl] if spec[sl]["kind"] != "product" else "product card of this room", "palette": M.hexes(b),
                             "need": f"{spec[sl]['w'] * posters.DPR}×{spec[sl]['h'] * posters.DPR} px"})
        if not why and b.get("mbr6") == "held_done":
            continue  # recomposed earlier and clean: waits for the tester
        if not need and repl:
            for sl in why:
                cur.setdefault(sl, None)
            if await M.change_held({**b}, cur, repl):
                await db.boards.update_one({"code": b["code"]}, {"$unset": {"mbr6_needs": ""}})
                for pid in repl.values():
                    use[pid] = use.get(pid, 0) + 1
                done.append(b["code"])
                continue
            need = [{"board": b["code"], "room": b.get("hero_room"), "level": b.get("level"), "slot": sl, "kind": spec[sl]["kind"], "picture_id": cur.get(sl), "reason": why[sl],
                     "palette": M.hexes(b), "need": "compose"} for sl in why]
        if need and not b.get("mbr6"):  # a legacy (pre-MBR6) hold the sweep cannot fix keeps its own state and Held-tab needs
            still.append(b["code"])
            continue
        if need and (b.get("mbr6") != "held:flaw" or b.get("mbr6_needs") != need):
            await db.boards.update_one({"code": b["code"]}, {"$set": {"mbr6": "held:flaw", "mbr6_needs": need}})
            await db.mbr6_changes.insert_one({"code": b["code"], "kind": "held:recheck", "at": now(), "restored": False, "needs": need,
                                              "old": {k: b.get(k) for k in ("poster", "poster_pool", "mb23_credits", "mb23_credit_render", "mb23_status", "hidden", "mb23_hold")},
                                              "old_state": {"mbr6": b.get("mbr6"), "mbr6_needs": b.get("mbr6_needs")}})
        if need:
            still.append(b["code"])
    print(json.dumps({"recomposed_for_review": len(done), "codes": done, "still_held": len(still)}))


async def needs():
    rows = []
    async for b in db.boards.find({**M.LIB, "mbr6": {"$regex": "^held:"}}, {"_id": 0, "code": 1, "mbr6_needs": 1}):
        rows += b.get("mbr6_needs") or []
    json.dump({"at": now(), "rows": rows}, open(f"{OUT}/needs.json", "w"), indent=1)
    print(json.dumps({"needs": len(rows), "boards": len({r["board"] for r in rows})}))


async def queue():
    changed = {c["code"] async for c in db.mbr6_changes.find({"restored": False}, {"code": 1})}
    passed = {(c["code"], c["render_id"]) async for c in db.mbr6_checks.find({}, {"_id": 0})}
    rows, ok = [], 0
    async for b in db.boards.find({**M.LIB, "$or": [{"mb23_status": "approved"}, {"mbr6": {"$exists": True}}]}, {"_id": 0}).sort("code", 1):
        if b.get("mb23_status") != "approved" and str(b.get("mbr6", "")).startswith("held:"):
            continue  # Held for a known flaw with no fix yet: nothing to review
        rid = await current_render(b)
        if (b["code"], rid) in passed:
            ok += 1
            continue
        rows.append({"board": b["code"], "status": b.get("mb23_status"), "render_id": rid, "changed_in_mbr6": b["code"] in changed, "room": b.get("hero_room"), "level": b.get("level")})
    rows.sort(key=lambda x: (not x["changed_in_mbr6"], x["status"] != "approved", x["board"]))
    json.dump({"at": now(), "rule": "only boards changed or never passed on their current render (approved: credited render; Held draft: newest live render)",
               "rows": rows}, open(f"{OUT}/review_queue.json", "w"), indent=1)
    print(json.dumps({"queue": len(rows), "changed_first": sum(r["changed_in_mbr6"] for r in rows), "drafts": sum(r["status"] != "approved" for r in rows),
                      "unrendered": sum(not r["render_id"] for r in rows), "passed_current": ok}))


if __name__ == "__main__":
    asyncio.run(globals()[sys.argv[1]]())
