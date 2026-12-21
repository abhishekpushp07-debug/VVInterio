"""Evening release (21 Dec): the Owner's HJ review as ONE reversible batch. Resolves tile numbers through the review_<category>.json files sent
to the Owner. --dry prints the per-category result; --apply writes it (one hj_undo record = one Undo; audit 'CTO on Owner authority (client meeting 21 Dec)').
Before-snapshot + diff → /app/memory/product/hj2/evening_before.json / evening_diff.json"""
import asyncio
import collections
import json
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import hj2  # noqa: E402
from core import db, now_iso  # noqa: E402

D = "/app/memory/product/hj2"
ACTOR = "CTO on Owner authority (client meeting 21 Dec)"
REJECT = {"baskets": ([11, 13, 19], "Flowers / produce are the hero, basket secondary"),
          "bookends": ({6: "Item not visible", 8: "Cluttered", 9: "Kitsch piggy bank", 13: "Item not visible", 19: "Item not visible", 20: "Duplicate scene of 19"}, None),
          "frames": ({3: "Frames tiny in room shot", 4: "Duplicate scene of 15", 18: "Frames tiny in room shot", 19: "Frames tiny in room shot"}, None),
          "jhoomar": ([1, 8, 12, 13, 18], "Fixture tiny in room shot"), "lamps": ([22], "Lamp tiny"),
          "mirrors": ({4: "Mirror tiny", 6: "Mirror tiny", 12: "Same room as 21", 13: "Same room as 21", 16: "Same scene as 5", 17: "Same room as 21", 20: "Same scene as 5"}, None),
          "pendant": ([10], "Pendant tiny"), "planters": ([16], "Plant tiny"), "rugs": ([2, 9, 13, 18], "Rug not clearly visible"),
          "sconces": ({18: "Sconce tiny", 20: "Washed out"}, None), "trays": ([12], "No tray visible"), "vases": ({4: "Light-bulb novelty", 13: "Washed out"}, None),
          "wall_art": ({7: "Faint / cropped", 11: "Tiny", 16: "Branded iPhone art"}, None), "wall_hangings": ([18], "Plant hides the macrame"),
          "wall_shelves": ({1: "Cluttered cosmetics", 7: "Lucky-cat dominates"}, None), "entryway": ([1, 2, 3, 4, 6, 7, 8, 9, 10], "Owner review: not for the meeting")}
RECAT = [("brass_urli", 2), ("brass_urli", 7), ("bookends", 5)]
EXPECT = {"baskets": 19, "bookends": 14, "boxes": 20, "brass_urli": 6, "clocks": 20, "diyas": 22, "frames": 17, "jhoomar": 15, "lamps": 24, "mirrors": 17, "pendant": 21,
          "planters": 22, "rugs": 15, "sconces": 19, "trays": 20, "vases": 23, "wall_art": 18, "wall_hangings": 22, "wall_plates": 16, "wall_shelves": 22}


def sheet(cat):
    return {int(k): v for k, v in json.load(open(f"{D}/review_{cat}.json")).items()}


async def plan():
    rej, recat, appr = {}, [], []
    cats = [f[7:-5] for f in os.listdir(D) if f.startswith("review_") and f.endswith(".json")]
    for cat in cats:
        m = sheet(cat)
        spec, why = REJECT.get(cat, ([], None))
        reasons = spec if isinstance(spec, dict) else {n: why for n in spec}
        for n, r in reasons.items():
            rej[m[n]["id"]] = (r, m[n]["status"], cat)
        for c, n in RECAT:
            if c == cat:
                recat.append(m[n]["id"])
        appr += [t["id"] for n, t in m.items() if t["status"] == "ready" and t["id"] not in rej]
    cat_of = {x["id"]: x["category"] async for x in db.hj_items.find({"id": {"$in": appr}}, {"_id": 0, "id": 1, "category": 1})}
    after = collections.Counter("vases" if i in recat else cat_of[i] for i in appr)
    return rej, recat, appr, dict(after)


async def main():
    rej, recat, appr, after = await plan()
    ok = after == EXPECT and len(appr) == 372 and sum(1 for r in rej.values() if r[1] == "ready") == 43
    print(json.dumps({"approve": len(appr), "reject_ready": sum(1 for r in rej.values() if r[1] == "ready"), "reject_held": sum(1 for r in rej.values() if r[1] == "held"),
                      "recategorise": len(recat), "per_category_after": after, "matches_owner_numbers": ok,
                      "diff": {k: (after.get(k), v) for k, v in EXPECT.items() if after.get(k) != v}}))
    if "--apply" not in sys.argv or not ok:
        return
    ids = list(rej) + appr
    before = await db.hj_items.find({"id": {"$in": ids}}, {"_id": 0, "id": 1, "category": 1, **{k: 1 for k in hj2.SNAP}}).to_list(len(ids))
    json.dump(before, open(f"{D}/evening_before.json", "w"), indent=1)
    uid = uuid.uuid4().hex
    await db.hj_undo.insert_one({"id": uid, "kind": "hj2", "before": before, "at": now_iso(), "note": "evening release review (one Undo)"})
    at, user = now_iso(), {"id": "cto", "name": ACTOR, "actor": ACTOR, "role": "Owner"}
    by_reason = collections.defaultdict(list)
    for i, (r, _, _) in rej.items():
        by_reason[r].append(i)
    for r, ii in by_reason.items():
        await db.hj_items.update_many({"id": {"$in": ii}}, {"$set": {"status": "rejected", "reviewed_by": ACTOR, "reviewed_at": at, "reason_label": r, "approved_by": None, "approved_at": None}})
        await hj2._audit(ii, "reject", user, {"status": "rejected", "reason": r}, uid)
    await db.hj_items.update_many({"id": {"$in": recat}}, {"$set": {"category": "vases"}})
    await hj2._audit(recat, "recategorise", user, {"category": "vases"}, uid)
    await db.hj_items.update_many({"id": {"$in": appr}}, {"$set": {"status": "approved", "reviewed_by": ACTOR, "reviewed_at": at, "approved_by": ACTOR, "approved_at": at}})
    await hj2._audit(appr, "approve", user, {"status": "approved"}, uid)
    now = await db.hj_items.find({"id": {"$in": ids}}, {"_id": 0, "id": 1, "category": 1, "status": 1, "reason_label": 1}).to_list(len(ids))
    b = {x["id"]: x for x in before}
    json.dump({"undo": uid, "changed": [{"id": x["id"], "from": {"status": b[x["id"]]["status"], "category": b[x["id"]]["category"]},
                                         "to": {k: x.get(k) for k in ("status", "category", "reason_label")}} for x in now]}, open(f"{D}/evening_diff.json", "w"), indent=1)
    print("applied · undo", uid)


asyncio.run(main())
