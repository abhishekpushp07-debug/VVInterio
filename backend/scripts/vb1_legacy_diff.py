"""VB1 proof — every existing family with a vibe: today's effective plan vs the pre-VB1 SEL1 computation (roomplan.py at e7bc235, loaded
side by side). Read only. → /app/memory/product/vb1/legacy_plan_diff.json
  identical      the whole plan JSON is byte-identical (ms removed)
  same_rows      every row identical except its picture (asset_id / match / item_key, plus the title a picture match supplies), changed only by the
                 CTO's VB1 picture rules (no whole-board picture as a product; verified look-alikes)
  sig_same       roomplan.sig unchanged → the family does NOT newly show "changed since vN"
Run: cd /app/backend && python scripts/vb1_legacy_diff.py"""
import asyncio
import importlib.util
import json
import subprocess
import sys

sys.path.insert(0, "/app/backend")
import roomplan  # noqa: E402
from core import db  # noqa: E402

PRE = "e7bc235"
PIC = ("asset_id", "match", "item_key", "lookalike", "title")


def load_pre():
    src = subprocess.run(["git", "show", f"{PRE}:backend/roomplan.py"], cwd="/app", capture_output=True, text=True, check=True).stdout
    open("/tmp/roomplan_pre.py", "w").write(src)
    spec = importlib.util.spec_from_file_location("roomplan_pre", "/tmp/roomplan_pre.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def strip(p):
    p = {k: v for k, v in p.items() if k != "ms"}
    return json.dumps(p, sort_keys=True, default=str)


def rows_wo_pics(p):
    return json.dumps([(r["id"], r["vibe"], r["pattern"], r["missing"], [{k: v for k, v in x.items() if k not in PIC} for x in r["products"]]) for r in p["rooms"]],
                      sort_keys=True, default=str)


async def main():
    pre = load_pre()
    pairs = {(r["family_id"], r["unit_id"]) async for r in db.card1_selections.find({"kind": {"$in": list(roomplan.LOOKS)}}, {"_id": 0, "family_id": 1, "unit_id": 1})}
    vb1 = {(r["family_id"], r["unit_id"]) async for r in db.card1_selections.find({"planner": "vb1"}, {"_id": 0, "family_id": 1, "unit_id": 1})}
    out = {"pre_vb1_code": PRE, "families_with_a_vibe": len(pairs), "vb1_stamped_skipped": len(pairs & vb1), "identical": 0, "same_rows": 0, "sig_same": 0,
           "different": [], "picture_only": []}
    for fid, uid in sorted(pairs - vb1):
        try:
            a, b = await pre.plan(fid, uid), await roomplan.plan(fid, uid)
        except Exception as e:  # noqa: BLE001
            out["different"].append({"family": fid, "unit": uid, "error": str(e)[:200]})
            continue
        out["sig_same"] += pre.sig(a) == roomplan.sig(b)
        if strip(a) == strip(b):
            out["identical"] += 1
            out["same_rows"] += 1
            continue
        if rows_wo_pics(a) == rows_wo_pics(b):
            out["same_rows"] += 1
            n = sum(1 for ra, rb in zip(a["rooms"], b["rooms"]) for x, y in zip(ra["products"], rb["products"]) if x != y)
            out["picture_only"].append({"family": fid, "unit": uid, "rows_with_another_picture": n})
        else:
            out["different"].append({"family": fid, "unit": uid})
    out["checked"] = len(pairs - vb1)
    out["newly_changed_since_version"] = out["checked"] - out["sig_same"]
    json.dump(out, open("/app/memory/product/vb1/legacy_plan_diff.json", "w"), indent=1)
    print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in out.items()}))


if __name__ == "__main__":
    asyncio.run(main())
