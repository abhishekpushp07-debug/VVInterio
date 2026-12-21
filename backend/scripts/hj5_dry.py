"""HJ5 P1: free-gates-only dry run → hj5/dry_run.json (no AI, no DB writes)."""
import asyncio, json
import hj5

rep = asyncio.run(hj5.dry_run(20))
tot = {"tried": sum(c["tried"] for c in rep.values()), "pass": sum(c["pass"] for c in rep.values())}
json.dump({"total": tot, "categories": rep}, open("/app/memory/product/hj5/dry_run.json", "w"), indent=1)
print(json.dumps(tot))
