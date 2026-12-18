"""V2.7 apartment-truth eye pass: every non-AI picture on the approved vibe posters, at the 2-up on-poster crop (602×401), 4 per sheet.
  python scripts/vibe2_truth.py sheets   → /tmp/v2t/t_*.jpg + vibe2/truth_pass.json
  python scripts/vibe2_truth.py reject '{"i": "reason"}'  → blocked everywhere (vibe_rejects "*"), then vibe1_review.py settle"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from vibe1_review import D, R, fetch, now  # noqa: E402

OUT, TMP = os.environ.get("TRUTH_OUT", "/app/memory/product/vibe2/truth_pass.json"), os.environ.get("TRUTH_TMP", "/tmp/v2t")


def sheets():
    from PIL import Image, ImageDraw
    os.makedirs(TMP, exist_ok=True)
    ai = {p["id"] for p in D.pictures.find({"$or": [{"kind": "ai"}, {"ai_made": True}]}, {"id": 1})}
    seen, man = {}, []
    for b in D.vibe_boards.find({"status": "approved"}, {"_id": 0, "id": 1, "rows": 1}).sort("id", 1):
        for r in b["rows"]:
            for p in r["pictures"]:
                if p["picture_id"] not in ai and p["picture_id"] not in seen:
                    seen[p["picture_id"]] = len(man)
                    man.append({"i": len(man), "picture_id": p["picture_id"], "room": r["room"], "board": b["id"], "asset_id": p["asset_id"], "focal": p.get("focal")})
    w, h, s = 602, 401, 30
    for k in range(0, len(man), 4):
        sheet = Image.new("RGB", (2 * w + 20, 2 * (h + s)), (245, 240, 232))
        d = ImageDraw.Draw(sheet)
        for j, m in enumerate(man[k:k + 4]):
            x, y = (j % 2) * (w + 20), (j // 2) * (h + s)
            d.text((x + 4, y + 5), f"#{m['i']} {m['room']} · {m['board']}", font=R.font(R.SANSB, 17), fill=(31, 26, 20))
            sheet.paste(R.crop(fetch(m["asset_id"]), w, h, m["focal"]), (x, y + s))
        sheet.save(f"{TMP}/t_{k // 4:02d}.jpg", quality=86)
    json.dump(man, open(OUT, "w"), indent=0)
    print(len(man), (len(man) + 3) // 4)


def reject(why):
    man = json.load(open(OUT))
    for i, reason in why.items():
        pid = man[int(i)]["picture_id"]
        D.vibe_picture_reviews.update_one({"picture_id": pid}, {"$set": {"picture_id": pid, "decision": "rejected", "reason": f"{os.environ.get('TRUTH_TAG', 'V2.7 apartment truth')}: {reason}", "round": os.environ.get("TRUTH_ROUND", "v2.7"),
                                                                          "by": "builder V2.7 apartment-truth eye pass (2-up poster crop)", "at": now()}}, upsert=True)
        D.vibe_rejects.update_one({"vibe_id": "*", "picture_id": pid}, {"$set": {"reason": f"{os.environ.get('TRUTH_TAG', 'V2.7 apartment truth')}: {reason}", "round": os.environ.get("TRUTH_ROUND", "v2.7"), "at": now()}}, upsert=True)
    print({"rejected": len(why), "checked": len(man)})


if __name__ == "__main__":
    sheets() if sys.argv[1] == "sheets" else reject(json.loads(sys.argv[2]))
