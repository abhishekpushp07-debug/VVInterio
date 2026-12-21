"""LIB1 before/after snapshot for every bulk pass: id → (kind, category, method); the diff report is saved in /app/memory/product/lib1/diffs/."""
import json
import os
from collections import Counter
from datetime import datetime, timezone

DIR = os.environ.get("LIB1_DIFF_DIR") or "/app/memory/product/lib1/diffs"  # a throwaway-DB test writes its report elsewhere
P = {"_id": 0, "id": 1, "kind": 1, "category": 1, "method": 1, "ai": 1, "staff": 1}


def _row(r):
    return [r.get("kind"), r.get("category"), r.get("method")]


def take(coll):
    return {r["id"]: _row(r) for r in coll.find({}, P)}


async def atake(coll):
    return {r["id"]: _row(r) async for r in coll.find({}, P)}


def report(tag, before, after, layers=None):
    """Write the diff (counts + every changed row, with whether it carries an AI / staff decision) and return the summary."""
    os.makedirs(DIR, exist_ok=True)
    ch = [i for i in before if after.get(i) != before[i]]
    new = [i for i in after if i not in before]
    gone = [i for i in before if i not in after]
    layers = layers or {}
    rows = [{"id": i, "before": before[i], "after": after.get(i), **layers.get(i, {})} for i in ch]
    out = {"tag": tag, "at": datetime.now(timezone.utc).isoformat(), "rows": len(after), "changed": len(ch), "new": len(new), "gone": len(gone),
           "changed_with_ai": sum(1 for r in rows if r.get("ai")), "changed_with_staff": sum(1 for r in rows if r.get("staff")),
           "by_change": dict(Counter(f"{r['before'][2]}→{(r['after'] or [None] * 3)[2]}" for r in rows).most_common(20)), "changed_rows": rows, "gone_ids": gone[:200]}
    path = f"{DIR}/{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')}-{tag}.json"
    json.dump(out, open(path, "w"), indent=1, default=str)
    return {k: v for k, v in out.items() if k not in ("changed_rows", "gone_ids")} | {"file": path}


def layers_of(coll, ids):
    return {r["id"]: {"ai": bool(r.get("ai")), "staff": bool(r.get("staff"))} for r in coll.find({"id": {"$in": list(ids)}}, {"_id": 0, "id": 1, "ai": 1, "staff": 1})}


async def alayers_of(coll, ids):
    return {r["id"]: {"ai": bool(r.get("ai")), "staff": bool(r.get("staff"))} async for r in coll.find({"id": {"$in": list(ids)}}, {"_id": 0, "id": 1, "ai": 1, "staff": 1})}
