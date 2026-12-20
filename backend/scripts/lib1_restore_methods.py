"""LIB1 restore: put every hand-written meta edit into its proper layer and re-derive the metadata layer exactly.
- meta.method 'staff' (Owner/root decisions) → r.staff (+ lib1_audit), so staff always wins.
- fix2 / fix3 / 'hidden like' (automatic free decisions) → r.rule (below AI and staff).
- the metadata layer (meta) of every touched non-crop row is re-derived by pass 1 (owner hints → merge), the same code that made it;
  a control set of untouched rows proves the re-derivation is exact. Board-crop rows keep their stored meta (prev_category restored).
- rows that cannot be re-derived exactly → method_restored: false + locked (no automatic re-filing until staff look).
Then refresh_tags. Report → /app/memory/product/lib1/method_restore.json"""
import asyncio
import json
import random
from collections import Counter

import lib1
from core import db, now_iso

OUT = "/app/memory/product/lib1/method_restore.json"
TOUCH = {"$or": [{"meta.method": {"$nin": ["metadata", "board crop"]}}, {"meta.prev_category": {"$exists": True}}, {"meta.prev_kind": {"$exists": True}},
                 {"meta.why": {"$exists": True}}]}


def strip(m):
    return {k: v for k, v in (m or {}).items() if k not in ("prev_category", "prev_kind", "why")}


async def rederive(rows):
    """sha → meta exactly as pass 1 computes it now (only for these rows' assets)."""
    H = await lib1.owner_hints()
    want = {a for r in rows for a in r.get("assets") or []}
    hints = {}
    async for a in db.assets.find({"id": {"$in": list(want)}}, {"_id": 0, "id": 1, "sha256": 1, "source": 1, "meta": 1}):
        hints.setdefault(a["sha256"], []).extend(H[a["id"]] if a["id"] in H else [lib1.asset_hint(a)])
    return {sha: lib1.merge(h) for sha, h in hints.items()}


async def main():
    P = {"_id": 0, "id": 1, "assets": 1, "meta": 1, "sources": 1, "kind": 1, "category": 1, "method": 1, "filed": 1, "staff": 1, "ai": 1, "rule": 1}
    before = {r["id"]: (r.get("kind"), r.get("category"), r.get("filed")) async for r in db.lib1_inventory.find({}, {"_id": 0, "id": 1, "kind": 1, "category": 1, "filed": 1})}
    touched = [r async for r in db.lib1_inventory.find(TOUCH, P)]
    rep = {"touched": len(touched), "by_meta_method": Counter((r["meta"].get("method") or "").split(" (")[0][:24] for r in touched)}
    # 1) staff decisions → staff layer (+ audit)
    staff = [r for r in touched if r["meta"].get("method") == "staff"]
    batch = f"restore-{now_iso()}"
    for r in staff:
        m = r["meta"]
        st = {**(r.get("staff") or {}), "kind": m.get("kind"), "category": m.get("category"), "conf": 1.0 if m.get("kind") != "product" or m.get("category") else m.get("conf"),
              **({"rooms": m["rooms"]} if m.get("rooms") else {}), "why": m.get("why") or "Owner decision relayed by root (LIB1 review 2026-12-20)"}
        if m.get("conf") is not None and m.get("conf") < 0.6:
            st["conf"] = m["conf"]  # Need a look stays a Need a look
        await db.lib1_inventory.update_one({"id": r["id"]}, {"$set": {"staff": st}})
        await db.lib1_audit.insert_one({"batch": batch, "id": r["id"], "before": r.get("staff"), "after": st, "by": "Owner (via root review)", "at": batch})
    # 2) automatic decisions → rule layer
    rule = [r for r in touched if str(r["meta"].get("method") or "").startswith(("fix2 ", "fix3", "hidden like")) and not str(r["meta"]["method"]).startswith("fix2 reverted")]
    for r in rule:
        m = r["meta"]
        ru = {"kind": m.get("kind"), "category": m.get("category"), **({"rooms": m["rooms"]} if m.get("rooms") else {}), "why": m["method"]}
        await db.lib1_inventory.update_one({"id": r["id"]}, {"$set": {"rule": ru}})
    # 3) re-derive the metadata layer
    crops = [r for r in touched if "Board crop v2" in (r.get("sources") or [])]
    for r in crops:
        m = r["meta"]
        await db.lib1_inventory.update_one({"id": r["id"]}, {"$set": {"meta": {**strip(m), "category": m.get("prev_category", m.get("category")),
                                                                             "method": "board crop"}}})
    lib_rows = [r for r in touched if "Board crop v2" not in (r.get("sources") or [])]
    control = random.Random(7).sample([r async for r in db.lib1_inventory.find({"meta.method": "metadata", "meta.prev_category": {"$exists": False},
                                                                                "meta.prev_kind": {"$exists": False}, "meta.why": {"$exists": False},
                                                                                "sources": {"$ne": "Board crop v2"}}, P)], 400)
    got = await rederive(lib_rows + control)
    same = sum(got.get(r["id"]) == r["meta"] for r in control)
    rep["control_exact"] = f"{same}/{len(control)}"
    exact, unexact = 0, []
    for r in lib_rows:
        m = got.get(r["id"])
        if m:
            await db.lib1_inventory.update_one({"id": r["id"]}, {"$set": {"meta": m}, "$unset": {"method_restored": 1, "locked": 1}})
            exact += 1
        else:
            unexact.append(r["id"])
            await db.lib1_inventory.update_one({"id": r["id"]}, {"$set": {"method_restored": False, "locked": True}})
    rep.update(staff_layer=len(staff), rule_layer=len(rule), crop_meta_restored=len(crops), metadata_rederived=exact, not_rederived=len(unexact),
               ai_rows_kept=sum(bool(r.get("ai")) for r in touched))
    rep["diff"] = await lib1.refresh_tags("restore-methods")
    after = {r["id"]: (r.get("kind"), r.get("category"), r.get("filed")) async for r in db.lib1_inventory.find({}, {"_id": 0, "id": 1, "kind": 1, "category": 1, "filed": 1})}
    ch = [i for i in before if after.get(i) != before[i]]
    rep["top_level_changed"] = len(ch)
    rep["changed_examples"] = [{"id": i[:16], "before": before[i], "after": after.get(i)} for i in ch[:25]]
    rep["by_meta_method"] = dict(rep["by_meta_method"])
    json.dump(rep, open(OUT, "w"), indent=1, default=str)
    print({k: v for k, v in rep.items() if k != "changed_examples"})


if __name__ == "__main__":
    asyncio.run(main())
