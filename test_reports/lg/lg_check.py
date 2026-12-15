"""LG-B area check: python lg_check.py <area|all> → loads each page (1440 + 390), reports page errors, green UI, dark surfaces,
and anything with blur / tint sitting on top of a photo (sampled at 5 points per visible photo). Read-only."""
import asyncio
import json
import sys

from lg_shots import AREAS, BASE, api, login, settle, PW, db
from playwright.async_api import async_playwright

EXTRA = {"design+": [("fit", "/studio/fit"), ("woa", "/woa"), ("posters", "/studio/posters"), ("films", "/films"), ("moodadmin", "/studio/moodboards"), ("item", "/library/item/beds:01"), ("starter", "/starter")],
         "societies+": [("library", "/masters/flat-types"), ("deleted", "/recently-deleted"), ("project2", "/masters/d119cef38f72")],
         "sell+": [("pricing", "/families/c2e14e50a00b/pricing"), ("utilisation", "/visits/utilisation")],
         "setup+": [("brand", "/studio/brand"), ("website", "/studio/website"), ("bands", "/studio/bands"), ("pitch", "/studio/pitch")],
         "data+": [("growth", "/studio/growth"), ("source", "/studio/source-usage"), ("outbox", "/outbox")]}
AREAS = {**AREAS, **EXTRA}

JS = r"""() => {
  const rgb = (s) => (s.match(/[\d.]+/g) || []).map(Number);
  const hsl = ([r, g, b]) => { r/=255; g/=255; b/=255; const M=Math.max(r,g,b), m=Math.min(r,g,b), l=(M+m)/2, d=M-m;
    if (!d) return [0,0,l]; const s=d/(1-Math.abs(2*l-1)); let h = M===r ? ((g-b)/d)%6 : M===g ? (b-r)/d+2 : (r-g)/d+4; return [(h*60+360)%360, s, l]; };
  const green = [], dark = [], cover = [];
  const vis = (el) => { const r = el.getBoundingClientRect(); return r.width > 4 && r.height > 4 && r.bottom > 0 && r.top < innerHeight; };
  for (const el of document.querySelectorAll("body *")) {
    if (!vis(el) || el.closest("img,video,canvas,svg image,[data-photo]")) continue;
    const cs = getComputedStyle(el);
    for (const [k, v] of [["bg", cs.backgroundColor], ["fg", cs.color], ["bd", cs.borderTopColor]]) {
      const c = rgb(v); if (c.length < 3 || (c.length > 3 && c[3] < 0.2)) continue;
      const [h, s, l] = hsl(c);
      if (h >= 85 && h <= 160 && s > 0.3 && l > 0.12 && l < 0.85 && (k !== "bg" || s > 0.3)) green.push(`${k} ${v} ${el.tagName}.${(el.className && el.className.baseVal === undefined ? el.className : "").toString().slice(0, 60)}`);
      if (k === "bg" && (c.length === 3 || c[3] > 0.6)) { const [, , L] = hsl(c); const r = el.getBoundingClientRect(); if (L < 0.2 && r.width * r.height > 40000) dark.push(`${v} ${el.tagName} ${Math.round(r.width)}x${Math.round(r.height)}`); }
    }
  }
  for (const img of document.querySelectorAll("img")) {
    if (!vis(img) || img.naturalWidth < 40) continue;
    const r = img.getBoundingClientRect();
    if (r.width < 60 || r.height < 60) continue;
    for (const [fx, fy] of [[.5,.5],[.2,.2],[.8,.2],[.2,.8],[.8,.8]]) {
      const x = r.left + r.width * fx, y = r.top + r.height * fy;
      if (x < 0 || y < 0 || x > innerWidth || y > innerHeight) continue;
      for (const el of document.elementsFromPoint(x, y)) {
        if (el === img) break;
        if (img.contains(el)) continue;
        const cs = getComputedStyle(el);
        const bf = cs.backdropFilter || cs.webkitBackdropFilter || "none";
        const c = rgb(cs.backgroundColor); const a = c.length > 3 ? c[3] : (c.length === 3 ? 1 : 0);
        const big = el.getBoundingClientRect(); const covers = big.width * big.height > r.width * r.height * 0.5;
        if (bf !== "none" || (covers && a > 0.05 && a < 0.95) || cs.filter !== "none")
          { cover.push(`${img.alt || img.src.slice(-40)} ← ${el.tagName}.${String(el.className).slice(0, 70)} bf=${bf} bg=${cs.backgroundColor}`); break; }
      }
    }
  }
  const imgFilter = [...document.querySelectorAll("img")].filter((i) => vis(i) && getComputedStyle(i).filter !== "none").map((i) => i.alt || i.src.slice(-40));
  return { green: [...new Set(green)].slice(0, 12), dark: [...new Set(dark)].slice(0, 6), cover: [...new Set(cover)].slice(0, 12), imgFilter: imgFilter.slice(0, 6),
           area: document.documentElement.dataset.area || null, testids: document.querySelectorAll("[data-testid]").length };
}"""


async def main(area):
    areas = list(AREAS) if area == "all" else area.split(",")
    tok = api("POST", "/auth/login", {"email": "owner@vvinterio.test", "password": PW})["token"]
    out, fam, sid = {}, None, None
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w, h in ((1440, 900), (390, 844)):
            ctx = await b.new_context(viewport={"width": w, "height": h})
            page = await ctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)[:160]))
            await login(page)
            for a in areas:
                for name, path in AREAS[a]:
                    if path == "TV":
                        continue
                    if path == "PRESENT":
                        if not fam:
                            fam = api("POST", "/families", {"name": "TEST_LG Check", "mobile": "9876501277"}, tok)["id"]
                            sid = api("POST", f"/families/{fam}/present", {}, tok)["id"]
                        path = f"/present/{sid}"
                    errs.clear()
                    await page.goto(BASE + path)
                    await settle(page)
                    r = await page.evaluate(JS)
                    r["errors"] = list(errs)
                    out[f"{a}/{name}/{w}"] = r
                    bad = {k: v for k, v in r.items() if k in ("green", "dark", "cover", "imgFilter", "errors") and v}
                    print(f"{a}/{name}/{w}", "area=", r["area"], "testids=", r["testids"], json.dumps(bad)[:900] if bad else "clean", flush=True)
            await ctx.close()
        await b.close()
    if fam:
        db.projects.delete_one({"id": fam, "name": {"$regex": "TEST_LG"}})
        db.present_sessions.delete_many({"family_id": fam})
    json.dump(out, open(f"/app/test_reports/lg/check_{area.replace(',', '_')}.json", "w"), indent=1)


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
