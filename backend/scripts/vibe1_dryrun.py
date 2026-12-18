"""VB1 dry run: compose all approved boards (no DB writes), print counts, write a report, render sample posters to memory/product/vibe1/renders/.
Run niced: nice -n 10 python scripts/vibe1_dryrun.py [CODE ...]"""
import io
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from PIL import Image  # noqa: E402

import vibe1_compose as V  # noqa: E402
import vibe1_render as R  # noqa: E402
from storage import get_object  # noqa: E402

OUT = "/app/memory/product/vibe1"


def fetcher(d):
    def fetch(aid):
        a = d.assets.find_one({"id": aid}, {"_id": 0, "variants": 1}) or {}
        v = a.get("variants") or {}
        best = v.get("original") or v.get("large")
        return Image.open(io.BytesIO(get_object(best["path"])[0])) if best else None
    return fetch


def main(samples):
    d = V.db()
    out = V.compose_all(d)
    ok = [o for o in out if o["status"] == "composed"]
    rep = {"boards": len(out), "would_compose": len(ok), "needs_more_rooms": len(out) - len(ok),
           "missing_by_room": dict(Counter(m for o in out if o["status"] != "composed" for m in o["missing_rooms"]).most_common()),
           "rooms_per_board": dict(sorted(Counter(len(o["rows"]) for o in ok).items())),
           "by_source_room": dict(Counter(o["source_room"] for o in ok).most_common()),
           "pictures_used": len({p["picture_id"] for o in ok for r in o["rows"] for p in r["pictures"]}),
           "max_uses": Counter(p["picture_id"] for o in ok for r in o["rows"] for p in r["pictures"]).most_common(1)[0][1],
           "needs_more_rooms_list": [{"code": o["source_code"], "title": o["title"], "missing": o["missing_rooms"]} for o in out if o["status"] != "composed"]}
    os.makedirs(f"{OUT}/renders", exist_ok=True)
    json.dump(rep, open(f"{OUT}/dryrun.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in rep.items() if k != "needs_more_rooms_list"}, indent=1))
    fetch = fetcher(d)
    for code in samples:
        vb = next(o for o in out if o["source_code"] == code)
        jpg, gates, meta = R.render(vb, fetch)
        open(f"{OUT}/renders/{code}-home-vibe.jpg", "wb").write(jpg)
        print(code, vb["title"], vb["rooms"], gates, meta, len(jpg))


if __name__ == "__main__":
    main(sys.argv[1:])
