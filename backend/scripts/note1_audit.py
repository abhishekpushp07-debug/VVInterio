"""NOTE1 pocket 1 audit (read only) + the phase snapshot (pocket 24 diffs it): every family flat's p7 Remarks text (sha), every confirmed version's
PDF sha, and the notes store size. → /app/memory/product/note1/audit.json + snap_p1.json.  --diff → snap_diff.json (0 changed is the rule).
Run: cd /app/backend && PYTHONPATH=. python scripts/note1_audit.py [--diff]"""
import asyncio
import hashlib
import json
import sys

from core import db

OUT = "/app/memory/product/note1"


def h(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()[:16]


async def snap():
    rem, n_rem, vv_fams, old_fams = {}, 0, 0, 0
    async for p in db.projects.find({"kind": "family"}, {"_id": 0, "id": 1, "sels": 1, "vv": 1}):
        vv_fams += bool(p.get("vv"))
        old_fams += not p.get("vv")
        for u, s in (p.get("sels") or {}).items():
            if isinstance(s, dict) and "remarks" in s:
                rem[f"{p['id']}:{u}"] = h(s.get("remarks"))
                n_rem += bool((s.get("remarks") or "").strip())
    ver = {v["id"]: v.get("pdf_sha256") async for v in db.pre5_versions.find({}, {"_id": 0, "id": 1, "pdf_sha256": 1})}
    import woa_snap
    return {"remarks": rem, "versions": ver, "woa": await woa_snap.cards(db)}, {"families_vv": vv_fams, "families_older": old_fams, "flats_with_p7_remarks_text": n_rem,
                                               "p7_remarks_fields": len(rem), "confirmed_versions": len(ver), "sum_notes_docs": await db.sum_notes.count_documents({})}


async def main(diff):
    s, audit = await snap()
    if not diff:
        json.dump(audit, open(f"{OUT}/audit.json", "w"), indent=1)
        json.dump(s, open(f"{OUT}/snap_p1.json", "w"))
        print(json.dumps(audit))
        return
    import woa_snap
    p1 = json.load(open(f"{OUT}/snap_p1.json"))
    woa_old = p1.pop("woa", None)
    rep = {k: {"at_p1": len(v), "now": len(s[k]), "changed": [i for i in v if i in s[k] and s[k][i] != v[i]], "gone": [i for i in v if i not in s[k]]} for k, v in p1.items()}
    if woa_old is not None:
        rep["woa_named"] = woa_snap.diff(woa_old, s["woa"])
    rep["total_changed"] = sum(len(v["changed"]) + len(v["gone"]) for v in rep.values() if isinstance(v, dict))
    json.dump(rep, open(f"{OUT}/snap_diff.json", "w"), indent=1)
    print(json.dumps({k: (v if not isinstance(v, dict) else {x: (len(y) if isinstance(y, list) else y) for x, y in v.items()}) for k, v in rep.items()}))


if __name__ == "__main__":
    asyncio.run(main("--diff" in sys.argv))
