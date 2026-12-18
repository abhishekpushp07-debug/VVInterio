"""BC1c: write the independent-tester queue (approved boards whose current render has no whole-poster check) and the source-flawed list. Read-only on boards.
  python scripts/vibe1_queue.py → vibe2/review_queue_next.json + vibe2/source_flawed.json, prints visible/queue/Needs-more-rooms counts"""
import json
import os
import sys
from collections import Counter
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import vibe1_compose as V  # noqa: E402

OUT = "/app/memory/product/vibe2"
LEVEL = {"royal": "Luxe", "modern": "Modern", "minimal": "Minimal"}


def run():
    d, at = V.db(), datetime.now(timezone.utc).isoformat()
    vis, q = Counter(), []
    for b in d.vibe_boards.find({"status": "approved"}, {"_id": 0, "id": 1, "level": 1, "title": 1, "render": 1, "poster_checked_at": 1, "poster_checked_render": 1}).sort("id", 1):
        rid = (b.get("render") or {}).get("asset_id")
        if b.get("poster_checked_at") and rid and b.get("poster_checked_render") == rid:
            vis[LEVEL.get(b.get("level"), b.get("level"))] += 1
        else:
            q.append({"board": b["id"], "level": LEVEL.get(b.get("level"), b.get("level")), "title": b.get("title"), "render_id": rid})
    json.dump({"for": "next independent tester pass (whole poster, full resolution) — not self-checked", "at": at, "boards": q}, open(f"{OUT}/review_queue_next.json", "w"), indent=1)
    rej = {x["picture_id"]: x.get("reason") for x in d.vibe_rejects.find({"vibe_id": "*"}, {"_id": 0})}
    sf = [{"board": x["vibe_id"], "source_code": x["vibe_id"].replace("VB-", ""), "room": x.get("room"), "picture_id": x["picture_id"],
           "reason": "source picture flawed", "flaw": x.get("reason") or rej.get(x["picture_id"])} for x in d.vibe_source_flawed.find({}, {"_id": 0}).sort("vibe_id", 1)]
    json.dump({"for": "BC2 room-board work (room boards not edited here)", "at": at, "boards": len({x["board"] for x in sf}), "pictures": sf},
              open(f"{OUT}/source_flawed.json", "w"), indent=1)
    print(json.dumps({"visible": dict(vis), "visible_total": sum(vis.values()), "queue": len(q), "queue_unrendered": sum(1 for x in q if not x["render_id"]),
                      "needs_more_rooms": d.vibe_boards.count_documents({"status": "needs_more_rooms"}), "source_flawed_boards": len({x["board"] for x in sf})}))


if __name__ == "__main__":
    run()
