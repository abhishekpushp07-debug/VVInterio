"""LG-C contrast audit (WCAG AA): every visible text element on 22 screens (1440 + 390). Background = ancestors composited over the page pearl;
glass gradients count as their white layer; sky buttons as their darkest stop. Large text (≥24px, or ≥18.66px bold) needs 3:1, the rest 4.5:1."""
import asyncio
import json
import sys

from lg_shots import BASE, login, settle
from playwright.async_api import async_playwright

PAGES = [("today", "/studio/home"), ("today", "/visits/today"), ("sell", "/families"), ("sell", "/families/c2e14e50a00b"), ("sell", "/leads"), ("sell", "/estimates"),
         ("design", "/indesign"), ("design", "/library"), ("design", "/boards"), ("design", "/studio/designs/MIN-06"), ("design", "/studio/fit"),
         ("societies", "/masters/dcd379aacebe"), ("societies", "/masters/flat-types"), ("setup", "/people"), ("setup", "/rate-book"), ("data", "/import"), ("data", "/ledger"),
         ("public", "/"), ("public", "/designs/minimal-06"), ("public", "/homes/green-meadows/C/1102"), ("public", "/price-calculator"), ("public", "/book-visit"), ("tv", "/tv")]

JS = r"""() => {
  const P = (s) => { const m = (s || "").match(/[\d.]+/g); if (!m) return null; const [r, g, b, a = 1] = m.map(Number); return [r, g, b, a]; };
  const lum = ([r, g, b]) => { const f = (c) => { c /= 255; return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const over = (top, under) => { const a = top[3]; return [top[0] * a + under[0] * (1 - a), top[1] * a + under[1] * (1 - a), top[2] * a + under[2] * (1 - a), 1]; };
  const layer = (el) => {
    const cs = getComputedStyle(el); const c = P(cs.backgroundColor); const img = cs.backgroundImage || "";
    const cls = String(el.className || "");
    if (/glow-primary|droplet-sky/.test(cls)) return [31, 116, 179, 1];
    if (img.includes("url(") && !img.includes("silk")) return "photo";
    if (img.includes("gradient") && (!c || c[3] < 0.05)) { const m = img.match(/rgba?\([^)]*\)/g) || []; const cols = m.map(P).filter(Boolean);
      const light = cols.filter((x) => lum(x) > 0.5 && x[3] > 0.3); if (light.length) { const x = light[light.length - 1]; return [x[0], x[1], x[2], Math.min(0.85, x[3])]; } return null; }
    return c && c[3] > 0.02 ? c : null;
  };
  const out = [];
  const seen = new Set();
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const t = walker.currentNode; if (!t.textContent.trim()) continue;
    const el = t.parentElement; if (!el || seen.has(el)) continue; seen.add(el);
    const r = el.getBoundingClientRect(); if (r.width < 2 || r.height < 2 || r.bottom < 0 || r.top > innerHeight * 2) continue;
    const cs = getComputedStyle(el); if (cs.visibility === "hidden" || +cs.opacity === 0 || el.closest("[aria-hidden=true],.sr-only")) continue;
    let fg = P(cs.color); if (!fg) continue;
    const stack = []; let photo = false; let op = 1;
    for (let a = el; a && a !== document.documentElement; a = a.parentElement) { const L = layer(a); if (L === "photo") { photo = true; break; } if (L) stack.push(L); op *= +getComputedStyle(a).opacity; }
    if (photo) continue;
    let bg = [251, 248, 243, 1];
    for (let i = stack.length - 1; i >= 0; i--) bg = over(stack[i], bg);
    fg = over([fg[0], fg[1], fg[2], fg[3] * op], bg);
    const L1 = lum(fg), L2 = lum(bg); const ratio = (Math.max(L1, L2) + 0.05) / (Math.min(L1, L2) + 0.05);
    const px = parseFloat(cs.fontSize), bold = +cs.fontWeight >= 600; const large = px >= 24 || (px >= 18.66 && bold);
    const need = large ? 3 : 4.5;
    const dis = el.closest("button:disabled,[aria-disabled=true],input:disabled");
    if (ratio < need && !dis) out.push({ text: t.textContent.trim().slice(0, 40), ratio: +ratio.toFixed(2), need, px, color: cs.color, cls: String(el.className || "").slice(0, 90), tag: el.tagName });
  }
  return { checked: seen.size, fails: out };
}"""


async def main():
    res = {}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w, h in ((1440, 900), (390, 844)):
            ctx = await b.new_context(viewport={"width": w, "height": h})
            page = await ctx.new_page()
            await login(page)
            for area, path in PAGES:
                await page.goto(BASE + path)
                await settle(page)
                r = await page.evaluate(JS)
                res[f"{path}@{w}"] = r
                print(f"{path}@{w}", "checked", r["checked"], "fails", len(r["fails"]), flush=True)
            await ctx.close()
        await b.close()
    json.dump(res, open(f"/app/test_reports/lg/lgc_contrast_{sys.argv[1] if len(sys.argv) > 1 else 'run'}.json", "w"), indent=1)
    from collections import Counter
    c = Counter((f["color"], f["cls"][:60]) for v in res.values() for f in v["fails"])
    for k, n in c.most_common(25):
        print(n, k)
    print("TOTAL fails", sum(len(v["fails"]) for v in res.values()), "checked", sum(v["checked"] for v in res.values()))


if __name__ == "__main__":
    asyncio.run(main())
