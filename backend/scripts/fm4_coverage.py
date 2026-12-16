"""FM4 coverage report: meeting-view options by tier for every fitted flat type, per category and per flat type.
python scripts/fm4_coverage.py OUT.json"""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import fm2br  # noqa: E402


async def main(out):
    lays = (await fm2br.layouts(user=None))["layouts"]
    tiers, cats, flats = {}, {}, []
    for l in lays:
        c = await fm2br.coverage(l["id"], user=None)
        t = {k: sum(r["tiers"][k] for r in c["rows"]) for k in c["tiers"]}
        for k, v in t.items():
            tiers[k] = tiers.get(k, 0) + v
        for r in c["rows"]:
            x = cats.setdefault(r["category"], {"pictures": 0, "gap": 0, "target": 0, "rows": 0})
            x["pictures"] += r["pictures"]; x["gap"] += r["gap"]; x["target"] += r["target"] or 0; x["rows"] += 1
        flats.append({"flat_type": l["name"], "id": l["id"], "tiers": t, **c["totals"]})
    json.dump({"layouts": len(lays), "all_tiers": tiers, "per_category": cats, "per_flat_type": flats}, open(out, "w"), indent=1)
    print({"layouts": len(lays), "all_tiers": tiers})


asyncio.run(main(sys.argv[1]))
