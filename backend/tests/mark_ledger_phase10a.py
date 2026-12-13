"""Append X10.01–X10.25 (Pending) to the v4 ledger; mark tested ones with --mark ID=note."""
import os, sys
from datetime import datetime, timezone
from pymongo import MongoClient
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
d = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
T = ["Look film manifest from the look's rooms, board and palette (REQ-521)", "In-browser player: Ken Burns, cross-fades, title / room captions / palette / end card (REQ-522)",
     "Film on style card + tour; paired TV mirrors play / pause / position (REQ-523)", "No prices in films (REQ-524)", "MP4 1080p render once per revision, cached (REQ-525)",
     "New look revision marks MP4 outdated, re-render on next request (REQ-526)", "Studio film from the Films library beside the auto film (REQ-527)", "Reduced motion: still slideshow with manual next (REQ-528)",
     "Public site shell + staff paths behind sign-in (REQ-529/530)", "Home hero (REQ-531)", "Find my flat + nearest flats (REQ-532/533)", "Public privacy rules (REQ-534)",
     "Public starting price toggle (REQ-535)", "Society pages (REQ-536)", "Website enquiry form + phone validation (REQ-537/538)", "Rate limit + honeypot (REQ-539)",
     "WhatsApp click-to-chat (REQ-540)", "English / हिन्दी toggle (REQ-541)", "SEO, OG images, sitemap, robots (REQ-542)", "Inspiration, public films, testimonials (REQ-543)",
     "Owner public content blocks (REQ-544)", "Rights page: bulk Mark Public / Make private with confirmation + audit (REQ-545)", "Privacy-friendly page views (REQ-546)",
     "Friendly 404 / error pages + public health page (REQ-547)", "Regression 10 + ledger"]
now = datetime.now(timezone.utc).isoformat()
for i, t in enumerate(T, 1):
    pid = f"X10.{i:02d}"
    d.pockets_v4.update_one({"id": pid}, {"$setOnInsert": {"id": pid, "area": "MASTER PLAN V4", "title": t, "status": "Pending", "pass": False, "note": "", "pdf_ref": "",
                                                          "phase": "LOOK FILMS · PUBLIC WEBSITE", "phase_code": "X10", "phase_name": "Look films · Public website", "phase_number": 35,
                                                          "updated_at": now, "updated_by": "E1 Cycle 10a"}}, upsert=True)
for arg in sys.argv[1:]:
    pid, note = arg.split("=", 1)
    d.pockets_v4.update_one({"id": pid}, {"$set": {"status": "Verified", "pass": True, "note": note, "updated_at": now, "updated_by": "E1 Cycle 10a"}})
print(d.pockets_v4.count_documents({"phase_code": "X10"}), d.pockets_v4.count_documents({}))
