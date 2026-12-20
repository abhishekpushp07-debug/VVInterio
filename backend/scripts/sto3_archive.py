"""STO3: move plain review files (screenshots, superseded sheets) to Supabase preview/archive/<date>/ and remove the local copies.
Index: /app/memory/archive_index.json. Usage: python scripts/sto3_archive.py"""
import datetime
import json
import mimetypes
import os
import sys

sys.path.insert(0, "/app/backend")
import supa1  # noqa: E402

IDX = "/app/memory/archive_index.json"
day = datetime.date.today().isoformat()
files = [os.path.join(d, f) for d, _, fs in os.walk("/app/test_reports") for f in fs if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))]
files += [f"/app/memory/product/lib1/{f}" for f in ("ai_pilot_sheet.png", "ai_pilot_boards.png", "board_sheet.png")]
idx = json.load(open(IDX)) if os.path.exists(IDX) else []
n = b = 0
for p in files:
    if not os.path.exists(p):
        continue
    key = f"preview/archive/{day}/{p.removeprefix('/app/').replace(' ', '_')}"
    data = open(p, "rb").read()
    supa1._put_small(key, data, mimetypes.guess_type(p)[0] or "application/octet-stream")
    idx.append({"local": p, "key": key, "bytes": len(data), "at": day})
    os.remove(p)
    n, b = n + 1, b + len(data)
json.dump(idx, open(IDX, "w"), indent=0)
print(f"archived {n} files · {b / 2 ** 20:.1f} MB → preview/archive/{day}/")
