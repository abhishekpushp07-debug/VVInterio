"""Cycle 8A: idempotent — append X8.01–X8.25 to the v4 ledger (Pending) and tag existing frozen versions template_version v1."""
import csv
import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv("/app/backend/.env")
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
TITLES = ("Brand settings page · Logo upload (light + dark, SVG/PNG) · Interim vector monogram wordmark · Brand on Present mode, TV, share pages, calculator PDF · "
          "Editorial board data model · Board image generation pipeline (AI, private, labelled) · Boards 1–9 from owner references · Boards 10–24 Indian-home styles · "
          "Link one editorial board to each of the 15 InDesign styles · Editorial board viewer (collage) · Editorial board on TV · Editorial boards inside Mood boards chapter · "
          "Board image approval · PDF template v2 cover (maroon + gold) · PDF theming from chosen board · PDF style pages · PDF editorial board page per room board · "
          "PDF favourites page · PDF price + remarks + signatures · Template versioning, old versions untouched · Print quality (images, fonts, Hindi) · "
          "Print-ready board card PDF · Contrast + legibility on dark pages · Regression of cycles 5–7 · Ledger + evidence").split(" · ")
PHASE = "Brand kit, editorial boards & premium PDF"
CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "source_data", "plan_v4_ledger.csv")


def main():
    now = datetime.now(timezone.utc).isoformat()
    for i, t in enumerate(TITLES, 1):
        pid = f"X8.{i:02d}"
        db.pockets_v4.update_one({"id": pid}, {"$setOnInsert": {"id": pid, "area": "MASTER PLAN V4", "note": None, "pass": "", "pdf_ref": "", "phase": PHASE.upper(), "phase_code": "X8",
                                                                "phase_name": PHASE, "phase_number": 33, "status": "Pending", "title": t, "updated_at": now, "updated_by": "import"}}, upsert=True)
    have = open(CSV, encoding="utf-8").read()
    if "X8.01," not in have:
        with open(CSV, "a", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            for i, t in enumerate(TITLES, 1):
                w.writerow([f"X8.{i:02d}", 33, PHASE, t, "Pending", ""])
    n = 0
    for f in db.projects.find({"kind": "family", "sels": {"$exists": True}}, {"_id": 0, "id": 1, "sels": 1}):
        for uid_, sel in (f.get("sels") or {}).items():
            for j, v in enumerate(sel.get("versions", [])):
                if "template_version" not in v:
                    db.projects.update_one({"id": f["id"]}, {"$set": {f"sels.{uid_}.versions.{j}.template_version": "v1"}})
                    n += 1
    print("ledger X8:", db.pockets_v4.count_documents({"phase_code": "X8"}), "versions tagged v1:", n)


if __name__ == "__main__":
    main()
