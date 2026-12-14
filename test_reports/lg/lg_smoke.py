"""Deploy-safety smoke: login · Families · Present → InDesign · Selection PDF (frozen hash) · public /designs/minimal-06. Cleans its TEST_ family."""
import asyncio
import hashlib
import json
import urllib.request

from lg_shots import BASE, PW, api, db, login, settle
from playwright.async_api import async_playwright

res = {}
UNIT = db.units.find_one({"site_id": "dcd379aacebe", "label": "C-1102"})["id"]


def pdf_check():
    tok = api("POST", "/auth/login", {"email": "owner@vvinterio.test", "password": PW})["token"]
    f, s = next((f, s) for f in db.projects.find({"sels": {"$exists": True}}, {"_id": 0, "id": 1, "sels": 1})
                for s in (f.get("sels") or {}).values() if (s or {}).get("versions"))
    v = s["versions"][-1]
    r = urllib.request.urlopen(urllib.request.Request(BASE + f"/api/families/{f['id']}/selections/{v['ref']}/pdf",
                                                      headers={"Authorization": "Bearer " + tok, "User-Agent": "x"}), timeout=90)
    d = r.read()
    res["selection_pdf"] = {"ref": v["ref"], "bytes": len(d), "hash_matches_frozen": hashlib.sha256(d).hexdigest() == v["pdf_hash"]}
    return tok


async def main():
    tok = pdf_check()
    fam = api("POST", "/families", {"name": "TEST_LG Smoke", "mobile": "9876501299", "unit_id": UNIT}, tok)["id"]
    sid = api("POST", f"/families/{fam}/present", {}, tok)["id"]
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch()
            page = await (await b.new_context(viewport={"width": 1440, "height": 900})).new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            await login(page)
            res["login"] = page.url.endswith("/studio/home")
            await page.goto(BASE + "/families")
            await settle(page)
            res["families_rows"] = await page.locator("[data-testid^=family-row]").count()
            await page.goto(BASE + f"/present/{sid}")
            await page.wait_for_selector("[data-testid=present-mode]", timeout=30000)
            await page.click("[data-testid=present-chapters-indesign]")
            await page.wait_for_selector("[data-testid=chapter-indesign]", timeout=30000)
            await settle(page)
            res["present_indesign"] = await page.locator("[data-testid=chapter-indesign] img").count()
            pub = await (await b.new_context(viewport={"width": 1440, "height": 900})).new_page()
            await pub.goto(BASE + "/designs/minimal-06")
            await settle(pub)
            res["public_design_imgs_loaded"] = await pub.evaluate("Array.from(document.images).filter(i => i.complete && i.naturalWidth > 0).length")
            res["public_design_title"] = await pub.locator("h1").first.inner_text()
            res["page_errors"] = errs
            await b.close()
    finally:
        db.projects.delete_one({"id": fam, "name": {"$regex": "TEST_LG"}})
        db.present_sessions.delete_many({"family_id": fam})
        res["cleaned"] = fam
    print(json.dumps(res, indent=1))


asyncio.run(main())
