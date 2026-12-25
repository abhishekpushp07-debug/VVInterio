"""Move CONT1 + HJ5 review-sheet PNGs to Supabase preview/archive/review_sheets/<path> and delete the local copies; .json stays.
Manifest: /app/memory/product/review_sheets_manifest.json (+ /app/memory/archive_index.json). Usage: python scripts/review_sheets_archive.py"""
import datetime
import json
import os
import sys

sys.path.insert(0, "/app/backend")
import supa1  # noqa: E402

MAN, IDX = "/app/memory/product/review_sheets_manifest.json", "/app/memory/archive_index.json"
day = datetime.date.today().isoformat()
files = sorted(os.path.join(d, f) for root in ("/app/memory/product/cont1", "/app/memory/product/hj5") for d, _, fs in os.walk(root) for f in fs if f.lower().endswith(".png"))
man = json.load(open(MAN)) if os.path.exists(MAN) else []
idx = json.load(open(IDX)) if os.path.exists(IDX) else []
n = b = 0
for p in files:
    key = f"preview/archive/review_sheets/{p.removeprefix('/app/memory/product/').replace(' ', '_')}"
    data = open(p, "rb").read()
    supa1._put_small(key, data, "image/png")
    row = {"local": p, "key": key, "bytes": len(data), "at": day}
    man.append(row)
    idx.append(row)
    os.remove(p)
    n, b = n + 1, b + len(data)
    json.dump(man, open(MAN, "w"), indent=0)
json.dump(idx, open(IDX, "w"), indent=0)
print(f"archived {n} files · {b / 2 ** 20:.1f} MB → preview/archive/review_sheets/")
