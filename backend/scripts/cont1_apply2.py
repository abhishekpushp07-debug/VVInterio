"""CONT1 batch 2 (CEO): WoA False ceiling + Beds 1–6 hide lists + best-copy-only in every bed duplicate group.
Safety: skip (and list) any tile used by an InDesign package / style / vibe / model / 'Use in my flat' set or a confirmed version."""
import asyncio
import json
import sys

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
import cont1  # noqa: E402
from core import db  # noqa: E402

OUT = "/app/memory/product/cont1"
KEEP = {"sheet_false_ceiling_woa_1": [6, 9, 10, 12, 13, 14, 15, 16, 17, 18, 20, 22, 23, 24], "sheet_false_ceiling_woa_2": [30], "sheet_false_ceiling_woa_3": [19, 20, 21, 22, 23, 26],
        "sheet_beds_1": [], "sheet_beds_2": [15, 27, 28, 29, 42, 44, 45, 46, 47], "sheet_beds_3": [1, 4, 7, 11, 15, 17, 23, 26, 27, 28, 29, 33, 38, 41, 44],
        "sheet_beds_4": [2, 4, 5, 6, 7, 8, 9, 10, 17, 18, 20, 21, 26, 27, 28, 29, 31, 35, 37, 41, 45, 47],
        "sheet_beds_5": [2, 3, 7, 8, 9, 10, 12, 13, 17, 21, 23, 24, 27, 28, 29, 30, 31, 35, 37, 38, 41, 42, 43, 45, 46]}
HIDE = {"sheet_beds_6": [1, 2, 8, 15, 22, 24, 25, 26, 27, 28, 29, 31, 34, 36, 39, 41, 45, 47, 48]}
REFS = ["package_revs", "packages", "indesign_styles", "vibe_boards", "models", "pre5_versions", "selections", "design_specs", "book2_options"]


def strings(x, out):
    if isinstance(x, dict):
        for v in x.values():
            strings(v, out)
    elif isinstance(x, list):
        for v in x:
            strings(v, out)
    elif isinstance(x, str):
        out.add(x)


async def used_tokens(cands):
    """Every string in the reference collections that equals a candidate's item key / id / asset / sha."""
    hit = {}
    for c in REFS:
        async for d in db[c].find({}, {"_id": 0}):
            s = set()
            strings(d, s)
            for t in s & cands:
                hit.setdefault(t, c)
    return hit


def toks(t):
    k = t["key"]
    return {x for x in (k, k.split(":", 1)[-1], t.get("asset_id"), t.get("sha")) if x}


async def main():
    sheets = {n: json.load(open(f"{OUT}/{n}.json")) for n in [*KEEP, *HIDE, *[f"sheet_beds_{i}" for i in range(7, 15)]]}
    want = {n: {t["tile"] for t in sheets[n] if t["tile"] not in KEEP[n]} if n in KEEP else set(HIDE.get(n, [])) for n in sheets}
    beds = [(n, t) for n in sheets if n.startswith("sheet_beds_") for t in sheets[n]]
    groups = {}
    for n, t in beds:
        if t.get("dup"):
            groups.setdefault(t["dup"], []).append((n, t))
    dup_hides = 0
    for g in groups.values():
        best = max(g, key=lambda nt: (nt[1]["kind"] != "item", nt[1]["q"]))  # room-styled render over cut-out, then q
        for n, t in g:
            if t is not best[1] and t["tile"] not in want[n]:
                want[n].add(t["tile"])
                dup_hides += 1
    cands = set().union(*[toks(t) for n in sheets for t in sheets[n] if t["tile"] in want[n]])
    hit = await used_tokens(cands)
    skipped, res = [], []
    for n in sheets:
        if not want[n]:
            continue
        ok = []
        for t in sheets[n]:
            if t["tile"] in want[n]:
                used = next((hit[x] for x in toks(t) if x in hit), None)
                (skipped.append({"sheet": n, "tile": t["tile"], "key": t["key"], "title": t["title"], "used_in": used}) if used else ok.append(t["tile"]))
        res.append(await cont1.apply_sheet(n, ok, by=f"CEO review, CONT1 {n}"))
    json.dump({"applied": res, "skipped": skipped, "dup_hides": dup_hides}, open(f"{OUT}/batch2_result.json", "w"), indent=1)
    print(json.dumps(res), "\nskipped", len(skipped), json.dumps(skipped)[:1500], "\ndup hides", dup_hides)


if __name__ == "__main__":
    asyncio.run(main())
