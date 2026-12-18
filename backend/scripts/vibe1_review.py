"""VB2 review by eye, resumable. Pictures are reviewed once each at the largest size and framing they get on a waiting poster (full-width 1304 px rows one per sheet, 2-up 692×461 tiles 4 per sheet; no downscale);
a round is 60 pictures, picked to complete the most boards first. Rejects carry a reason and are never picked again anywhere.
  python scripts/vibe1_review.py next            → builds round sheets in /tmp/vb2/ + manifest
  python scripts/vibe1_review.py decide R '{"3": "people", ...}'   → records the round (every unlisted picture approved)
  python scripts/vibe1_review.py settle          → recompose with rejects, approve boards whose every picture passed, report
  python scripts/vibe1_review.py export          → Needs-more-rooms list + eligible picture counts per style/level/room (content gap)"""
import io
import json
import os
import sys
from collections import Counter
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from PIL import Image, ImageDraw  # noqa: E402

import vibe1_compose as V  # noqa: E402
import vibe1_render as R  # noqa: E402
from storage import get_object  # noqa: E402

D = V.db()
OUT, TMP = "/app/memory/product/vibe1", "/tmp/vb2"
TW, TH, STRIP = 692, 461, 34


def now():
    return datetime.now(timezone.utc).isoformat()


def reviewed():
    return {r["picture_id"]: r for r in D.vibe_picture_reviews.find({}, {"_id": 0})}


def fetch(aid):
    a = D.assets.find_one({"id": aid}, {"_id": 0, "variants": 1}) or {}
    v = a.get("variants") or {}
    best = v.get("original") or v.get("large")
    return Image.open(io.BytesIO(get_object(best["path"])[0])).convert("RGB")


def next_round(n=60):
    done = reviewed()
    boards = list(D.vibe_boards.find({"status": "composed"}, {"_id": 0}))
    need = {b["id"]: {p["picture_id"] for r in b["rows"] for p in r["pictures"]} - set(done) for b in boards}
    info = {p["picture_id"]: (p, r["room"], b["id"]) for b in boards for r in b["rows"] for p in r["pictures"]}
    pick = []
    for bid in sorted(need, key=lambda k: len(need[k])):  # boards closest to complete first
        for pid in sorted(need[bid]):
            if pid not in pick and len(pick) < n:
                pick.append(pid)
    rnd = max([r["round"] for r in D.vibe_rounds.find({}, {"round": 1}) if isinstance(r.get("round"), int)] or [0]) + 1  # never reuse a round number
    os.makedirs(TMP, exist_ok=True)
    man, boxes = [], {}
    for b in boards:  # the largest box each picture gets on any waiting poster, so the review sees it at its poster size and framing
        _, ops, _, _ = R.plan(b, ImageDraw.Draw(Image.new("RGB", (10, 10))))
        for op in ops:
            if op[0] == "pic" and op[2]["picture_id"] in pick and op[1][2] * op[1][3] > boxes.get(op[2]["picture_id"], (0, 0))[0] * boxes.get(op[2]["picture_id"], (0, 0))[1]:
                boxes[op[2]["picture_id"]] = (op[1][2], op[1][3])
    wide = [pid for pid in pick if boxes.get(pid, (TW, TH))[0] > TW]
    small = [pid for pid in pick if pid not in wide]
    sheets = [[pid] for pid in wide] + [small[k:k + 4] for k in range(0, len(small), 4)]
    i = 0
    for sn, group in enumerate(sheets):
        bw, bh = (boxes[group[0]] if len(group) == 1 and group[0] in wide else (TW, TH))
        cols = 1 if bw > TW else 2
        sheet = Image.new("RGB", (cols * bw + (cols - 1) * 20, ((len(group) + cols - 1) // cols) * (bh + STRIP)), (245, 240, 232))
        d = ImageDraw.Draw(sheet)
        for k, pid in enumerate(group):
            p, room, bid = info[pid]
            x, y = (k % cols) * (bw + 20), (k // cols) * (bh + STRIP)
            d.text((x + 4, y + 6), f"#{i}  {room}  ·  {pid}  ·  {bid}", font=R.font(R.SANSB, 18), fill=(31, 26, 20))
            sheet.paste(R.crop(fetch(p["asset_id"]), bw, bh, p.get("focal")), (x, y + STRIP))
            man.append({"i": i, "picture_id": pid, "room": room, "board": bid})
            i += 1
        sheet.save(f"{TMP}/r{rnd}_s{sn:02d}.jpg", quality=88)
    D.vibe_rounds.insert_one({"round": rnd, "pictures": man, "at": now(), "decided": False})
    print(json.dumps({"round": rnd, "pictures": len(man), "sheets": len(sheets)}))


def decide(rnd, rejects):
    r = D.vibe_rounds.find_one({"round": rnd})
    for m in r["pictures"]:
        why = rejects.get(str(m["i"]))
        D.vibe_picture_reviews.update_one({"picture_id": m["picture_id"]}, {"$set": {"picture_id": m["picture_id"], "decision": "rejected" if why else "approved", "reason": why,
                                                                                      "room": m["room"], "round": rnd, "by": "builder eye review (full tile size)", "at": now()}}, upsert=True)
        if why:
            D.vibe_rejects.update_one({"vibe_id": "*", "picture_id": m["picture_id"]}, {"$set": {"reason": why, "round": rnd, "at": now()}}, upsert=True)
            V.note_row_reject(D, m["picture_id"], now(), why)  # BC1 two-strikes rule; BC1c source-flawed record
    D.vibe_rounds.update_one({"round": rnd}, {"$set": {"decided": True, "rejected": len(rejects), "decided_at": now()}})
    print(json.dumps({"round": rnd, "approved": len(r["pictures"]) - len(rejects), "rejected": len(rejects)}))


def settle():
    os.system(f"cd {os.path.dirname(os.path.dirname(os.path.abspath(__file__)))} && nice -n 10 python vibe1_worker.py compose")
    ok = {k for k, v in reviewed().items() if v["decision"] == "approved"}
    n = Counter()
    for b in D.vibe_boards.find({"status": {"$in": ["composed", "approved"]}}, {"_id": 0, "id": 1, "rows": 1, "status": 1}):
        ids = {p["picture_id"] for r in b["rows"] for p in r["pictures"]}
        if ids <= ok:
            D.vibe_boards.update_one({"id": b["id"]}, {"$set": {"status": "approved", "review": {"decision": "approved", "by": "builder eye review", "at": now(),
                                                                                                "pictures": len(ids)}}})
            n["approved"] += 1
        else:
            n["waiting"] += 1
    n["needs_more_rooms"] = D.vibe_boards.count_documents({"status": "needs_more_rooms"})
    print(json.dumps(n))


def export():
    boards, posters, pics = V.load(D)
    blocked = {("*", x["picture_id"]) for x in D.vibe_rejects.find({}, {"_id": 0, "picture_id": 1})}
    ok = [p for p in pics.values() if not V.gate_pic(p) and ("*", p["id"]) not in blocked]
    rows = []
    for vb in D.vibe_boards.find({"status": "needs_more_rooms"}, {"_id": 0}).sort("source_code", 1):
        for room in vb["missing_rooms"]:
            have = sum(1 for p in ok if p.get("room_class") in V.room_set(room) and p.get("style") in vb["styles"] and V.level_ok(p, vb["level"], set(vb["styles"])))
            rows.append({"board": vb["source_code"], "title": vb["title"], "level": vb["level"], "styles": " ".join(vb["styles"]), "missing_room": room,
                         "eligible_pictures_now": have, "needed": 1})
    gap = Counter((r["level"], r["missing_room"]) for r in rows)
    with open(f"{OUT}/needs_more_rooms.csv", "w") as f:
        f.write("board,title,level,styles,missing_room,eligible_pictures_now,needed\n")
        for r in rows:
            f.write(",".join(f'"{r[k]}"' for k in ("board", "title", "level", "styles", "missing_room", "eligible_pictures_now", "needed")) + "\n")
    json.dump({"boards": len({r["board"] for r in rows}), "rows": len(rows), "gap_by_level_room": {f"{a} · {b}": n for (a, b), n in gap.most_common()}},
              open(f"{OUT}/needs_more_rooms_summary.json", "w"), indent=1)
    print(json.dumps({"boards": len({r["board"] for r in rows}), "rows": len(rows)}))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "next":
        next_round()
    elif cmd == "decide":
        decide(int(sys.argv[2]), json.loads(sys.argv[3]))
    elif cmd == "settle":
        settle()
    else:
        export()
