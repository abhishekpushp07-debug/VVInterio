"""TOUR1 T1.2 / T1.3 (preview): add the Marine walkthrough and the Atelier film to the library, linked to no flat, with a cover each.
python scripts/tour1_seed.py [marine|atelier|both] → JSON. Add-only and re-runnable; never writes tour_links / film_links."""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import cv2  # noqa: E402
from starlette.concurrency import run_in_threadpool  # noqa: E402

import tour1  # noqa: E402
from core import db, now_iso  # noqa: E402
from media import make_asset  # noqa: E402

LOCAL_FILM = "/opt/vv_uploads/Atelier_Mobile.mp4"  # read only for the cover frame; the film itself plays from its public URL
COVER_AT_S = 6  # the living room, first calm frame


def film_frame():
    c = cv2.VideoCapture(LOCAL_FILM)
    c.set(cv2.CAP_PROP_POS_MSEC, COVER_AT_S * 1000)
    ok, f = c.read()
    assert ok, "could not read the cover frame"
    return cv2.imencode(".jpg", f, [cv2.IMWRITE_JPEG_QUALITY, 86])[1].tobytes()


async def cover(key, data, title):
    a = await run_in_threadpool(make_asset, "fm1", key, data, "image/jpeg", {"title": title})
    await db.assets.update_one({"id": a["id"]}, {"$setOnInsert": a}, upsert=True)
    return a["id"]


async def screenshot(url):
    import posters
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(executable_path=posters.chrome_path(), args=["--no-sandbox", "--disable-dev-shm-usage", "--use-gl=swiftshader"])
        p = await b.new_page(viewport={"width": 1280, "height": 720})
        await p.goto(url, wait_until="load", timeout=30000)
        await p.wait_for_timeout(8000)
        png = await p.screenshot(type="jpeg", quality=84)
        await b.close()
    return png


async def main(which):
    at, out = now_iso(), {}
    links_before = [await db.tour_links.count_documents({}), await db.film_links.count_documents({})]
    if which in ("marine", "both"):
        have = await db.tours.find_one({"id": tour1.MARINE_ID}, {"_id": 0, "cover_asset": 1})
        cid = (have or {}).get("cover_asset") or await cover("cover-tour1-marine", await screenshot(tour1.MARINE_ROOT + "?view=pano"), "Marine walkthrough cover")
        out["marine_added"] = await tour1.add(db, tour1.marine(at, cid))
    if which in ("atelier", "both"):
        have = await db.tours.find_one({"id": tour1.ATELIER_ID}, {"_id": 0, "cover_asset": 1})
        cid = (have or {}).get("cover_asset") or await cover("cover-tour1-atelier", await run_in_threadpool(film_frame), "Atelier film cover (frame at 0:06)")
        out["atelier_added"] = await tour1.add(db, tour1.atelier(at, cid))
    out["links_before_after"] = [links_before, [await db.tour_links.count_documents({}), await db.film_links.count_documents({})]]
    out["entries_linked"] = await db.tour_links.count_documents({"tour_id": {"$in": [tour1.MARINE_ID, tour1.ATELIER_ID]}})
    print(json.dumps(out))


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "both"))
