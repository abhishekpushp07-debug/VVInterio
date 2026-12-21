"""BOOK2 test helper: older families' default book PDFs built in-process with the cover date pinned (the date of the sha_before snapshot), so a
byte comparison means 'the same pages' on any day. Prints {family id: sha_live | error}. Usage: python book2_pinned.py "<date>" fid,fid,… [no-note1]
(no-note1: NOTE1 notes / remarks left out, to prove the rest of each book is byte-identical)"""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, "/app/backend")
_E = __import__("dotenv").dotenv_values("/app/backend/.env")
os.environ.update({k: v for k, v in _E.items() if v is not None})
import book1  # noqa: E402
from book2_snapshot import sha_live  # noqa: E402
from core import db  # noqa: E402


async def main(date, fids, no_note1=False):
    book1.today = lambda: date
    if no_note1:
        import note1

        async def none(fid, unit):
            return {}, []
        note1.for_book = none
    u = await db.users.find_one({"email": "owner@vvinterio.test"}, {"_id": 0})
    out = {}
    for fid in fids:
        f = await db.projects.find_one({"id": fid}, {"flats": 1})
        if not f:
            continue
        uid = ((f.get("flats") or [{}])[0]).get("unit_id")
        try:
            out[fid] = sha_live((await book1.book_pdf(fid, uid, u)).body)
        except Exception as e:  # noqa: BLE001
            out[fid] = f"error: {e}"[:200]
    print(json.dumps(out))


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], sys.argv[2].split(","), "no-note1" in sys.argv[3:]))
