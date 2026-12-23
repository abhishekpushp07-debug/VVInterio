"""CONT1 batch 3 (CEO): approved AI first-pass proposals → per source sheet, audit-first + Undo, same safety skips as batch 2."""
import asyncio
import glob
import json
import sys

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
import cont1  # noqa: E402
from cont1_apply2 import OUT, toks, used_tokens  # noqa: E402

KEEP = {("home_jewels_free", 1): {43, 45}, ("home_jewels_free", 2): {7, 21, 26, 29}}


async def main():
    by_sheet = {}
    for name in ("beds", "home_jewels_free"):
        for f in sorted(glob.glob(f"{OUT}/proposed_hides_{name}_*.json")):
            n = int(f.rsplit("_", 1)[1].split(".")[0])
            for t in json.load(open(f)):
                if t["tile"] not in KEEP.get((name, n), set()):
                    by_sheet.setdefault(t["sheet"], set()).add(t["sheet_tile"])
    sheets = {s: json.load(open(f"{OUT}/{s}.json")) for s in by_sheet}
    cands = set().union(*[toks(t) for s, ts in sheets.items() for t in ts if t["tile"] in by_sheet[s]])
    hit = await used_tokens(cands)
    res, skipped = [], []
    for s, ts in sheets.items():
        ok = []
        for t in ts:
            if t["tile"] in by_sheet[s]:
                used = next((hit[x] for x in toks(t) if x in hit), None)
                (skipped.append({"sheet": s, "tile": t["tile"], "key": t["key"], "title": t["title"][:60], "used_in": used}) if used else ok.append(t["tile"]))
        res.append(await cont1.apply_sheet(s, ok, by=f"CEO review, CONT1 proposals {s}"))
    json.dump({"applied": res, "skipped": skipped}, open(f"{OUT}/batch3_result.json", "w"), indent=1)
    print(sum(r["hidden"] for r in res if "beds" in r["sheet"]), sum(r["hidden"] for r in res if "jewels" in r["sheet"]), "skipped", len(skipped), json.dumps(skipped)[:800])


if __name__ == "__main__":
    asyncio.run(main())
