"""MBR2 R2.4 picture review by eye: contact sheets of the new mbr2_src Candidates, then apply decisions (approve / reject with a reason).
python scripts/mbr2_pictures.py rights            → discard Candidates without author, source and licence (reason recorded)
python scripts/mbr2_pictures.py sheets            → memory/product/mbr2/pictures/sheet_NN.jpg + sheet_NN.json (index → picture id)
python scripts/mbr2_pictures.py apply FILE.json   → {"approve": [idx…], "reject": {"idx": "reason"}, "sheet": NN}
python scripts/mbr2_pictures.py summary
Needs TOKEN (studio bearer) and API (e.g. http://localhost:8001/api) in the environment to read thumbnails."""
import io
import json
import os
import sys
from datetime import datetime, timezone

import httpx
from dotenv import load_dotenv
from PIL import Image, ImageDraw, ImageFont
from pymongo import MongoClient

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
d = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
OUT = "/app/memory/product/mbr2/pictures"
Q = {"batch_id": {"$regex": "^mbr2_src"}}
BANNED = ("pinterest", "google")
CELL, COLS, PER = 300, 8, 48


def now():
    return datetime.now(timezone.utc).isoformat()


def rights_ok(p):
    c, lic = p.get("credit") or {}, p.get("licence") or {}
    who = c.get("name") or c.get("author") if isinstance(c, dict) else c
    src = p.get("landing_url") or (c.get("url") if isinstance(c, dict) else None)
    blob = json.dumps({k: p.get(k) for k in ("credit", "landing_url", "source", "provider")}).lower()
    return bool(who and src and (lic.get("label") or lic.get("id")) and p.get("source")) and not any(b in blob for b in BANNED)


def rights():
    bad = [p["id"] for p in d.pictures.find({**Q, "status": "Candidate"}, {"_id": 0}) if not rights_ok(p)]
    d.pictures.update_many({"id": {"$in": bad}}, {"$set": {"status": "Rejected", "mbr2_review": {"decision": "rejected", "reason": "no author, source or licence — discarded", "at": now()}}})
    print(json.dumps({"discarded_no_rights": len(bad)}))


def sheets():
    os.makedirs(OUT, exist_ok=True)
    pics = list(d.pictures.find({**Q, "status": "Candidate", "mbr2_review": {"$exists": False}, "asset_id": {"$exists": True}},
                                {"_id": 0, "id": 1, "asset_id": 1, "room_class": 1, "query": 1}).sort([("room_class", 1), ("id", 1)]))
    done = len([f for f in os.listdir(OUT) if f.endswith(".json") and f.startswith("sheet_")])
    font = ImageFont.load_default()
    h = {"Authorization": f"Bearer {os.environ['TOKEN']}"}
    with httpx.Client(timeout=30, headers=h) as c:
        for k in range(0, len(pics), PER):
            chunk, n = pics[k:k + PER], done + k // PER + 1
            rows = (len(chunk) + COLS - 1) // COLS
            sheet = Image.new("RGB", (COLS * CELL, rows * (CELL + 18)), "white")
            dr = ImageDraw.Draw(sheet)
            for i, p in enumerate(chunk):
                r = c.get(f"{os.environ['API']}/media/{p['asset_id']}/thumb")
                im = Image.open(io.BytesIO(r.content)).convert("RGB") if r.status_code == 200 else Image.new("RGB", (CELL, CELL), "#ccc")
                im.thumbnail((CELL - 6, CELL - 6))
                x, y = (i % COLS) * CELL, (i // COLS) * (CELL + 18)
                sheet.paste(im, (x + 3, y + 3))
                dr.rectangle([x + 3, y + 3, x + 46, y + 22], fill="black")
                dr.text((x + 7, y + 6), str(i + 1), fill="white", font=font)
                dr.text((x + 4, y + CELL + 2), f"{p['room_class']}", fill="black", font=font)
            sheet.save(f"{OUT}/sheet_{n:02d}.jpg", quality=72)
            json.dump({str(i + 1): p["id"] for i, p in enumerate(chunk)}, open(f"{OUT}/sheet_{n:02d}.json", "w"))
            print(f"sheet_{n:02d}", len(chunk))


def apply(f):
    dec = json.load(open(f))
    idx = json.load(open(f"{OUT}/sheet_{dec['sheet']:02d}.json"))
    ok, rej = 0, 0
    for i, pid in idx.items():
        if i in dec.get("skip", {}):  # fine picture, but no held board uses its room: left as a Candidate
            d.pictures.update_one({"id": pid}, {"$set": {"mbr2_review": {"decision": "skipped", "reason": dec["skip"][i], "sheet": dec["sheet"], "at": now()}}})
        elif i in dec.get("reject", {}):
            d.pictures.update_one({"id": pid}, {"$set": {"status": "Rejected", "mbr2_review": {"decision": "rejected", "reason": dec["reject"][i], "sheet": dec["sheet"], "at": now()}}})
            rej += 1
        else:  # every picture not rejected on the sheet was looked at and approved
            d.pictures.update_one({"id": pid}, {"$set": {"status": "Approved", "mbr2_review": {"decision": "approved", "sheet": dec["sheet"], "at": now()}}})
            ok += 1
    print(json.dumps({"sheet": dec["sheet"], "approved": ok, "rejected": rej}))


def summary():
    rows = list(d.pictures.find(Q, {"_id": 0, "status": 1, "source": 1, "room_class": 1, "mbr2_review": 1}))
    by = {}
    for r in rows:
        k = (r["source"], r["status"])
        by[f"{k[0]}:{k[1]}"] = by.get(f"{k[0]}:{k[1]}", 0) + 1
    rr = d.picture_rejects.count_documents({"batch_id": {"$regex": "^mbr2_src"}}) if "picture_rejects" in d.list_collection_names() else None
    print(json.dumps({"pictures": len(rows), "by_source_status": by, "auto_gate_rejects": rr}))


if __name__ == "__main__":
    a = sys.argv[1]
    {"rights": rights, "sheets": sheets, "summary": summary}[a]() if a != "apply" else apply(sys.argv[2])
