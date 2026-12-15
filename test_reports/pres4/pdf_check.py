"""PRES4 Q-773 / Q-774: build NEW Selection PDFs for P-101, P-102 (mirrored) and C-1102 as dry runs (nothing saved), extract text, scan for price strings, save cover images.
Usage: python pdf_check.py"""
import asyncio
import json
import os
import re
import sys

from dotenv import dotenv_values

E = dotenv_values("/app/backend/.env")
for k, v in E.items():
    os.environ.setdefault(k, v)
sys.path.insert(0, "/app/backend")
OUT = "/app/test_reports/pres4"
FLATS = {"P-101": ("64591245f038", None), "P-102 (mirrored)": ("5e1f9f58459d", "64591245f038"), "C-1102": ("1741ed7d2279", None)}
PRICE = re.compile(r"₹|\brs\.?\s?\d|\bprice|\branges?\b|\bbudget|\bgst extra\b|\blakh|\bcrore|\binr\b|\bindicative\b|\bcost", re.I)


async def main():
    import pymupdf
    from selection import context
    from selreview import snapshot
    from selpdf_v2 import build_v2
    res = {}
    for name, (fid, borrow) in FLATS.items():
        c = await context(fid)
        if borrow and not c["sel"].get("chosen"):  # dry run only: borrow P-101's chosen design in memory (same flat type) — nothing is written
            c["sel"]["chosen"] = (await context(borrow))["sel"]["chosen"]
        s = await snapshot(c, {"name": "PRES4 check"})
        s["date"] = "dry run"
        data, meta = await build_v2({**s, "rooms": [dict(r) for r in s["rooms"]]}, f"SEL-DRYRUN-{name[:5]}", "https://example.invalid", None)
        slug = name.split()[0]
        open(f"{OUT}/new_{slug}.pdf", "wb").write(data)
        doc = pymupdf.open("pdf", data)
        doc[0].get_pixmap(dpi=80).save(f"{OUT}/cover_{slug}.png")
        text = "\n".join(p.get_text() for p in doc)
        open(f"{OUT}/new_{slug}.txt", "w").write(text)
        hits = sorted({m.group(0) for m in PRICE.finditer(text)})
        res[name] = {"pages": doc.page_count, "cover_plan": meta["cover_plan"], "plan": s.get("plan2d"), "price_hits": hits,
                     "snapshot_price_keys": [k for k in s if "price" in k.lower()]}
    print(json.dumps(res, indent=1, default=str))
    json.dump(res, open(f"{OUT}/pdf_check.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    asyncio.run(main())
