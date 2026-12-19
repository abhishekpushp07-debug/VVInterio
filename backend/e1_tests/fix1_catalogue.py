"""FIX1 test catalogue with an answer key: 9 pages — cover, about (text only), 2 × 2 grids (name line + 'CODE · W × D × H cm'),
3 × 3 grid (Ø × H), hero + text, a scanned page (one raster, 3 products, caption baked in), price list and contact (text only).
  build() → (pdf bytes, answer) where answer = [{"page", "code", "name", "size": {w,d,h} | None, "scan": bool}]
  python e1_tests/fix1_catalogue.py /tmp/fix1_catalogue.pdf  → writes the PDF + /tmp/fix1_catalogue.json"""
import io
import json
import os
import sys

import pymupdf
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uitest_audit1_fixture import photo  # noqa: E402

NAMES = ["Aria table lamp", "Noor lamp", "Kesar lamp", "Tara lamp", "Leela lamp", "Mira lamp", "Saanj lamp", "Roshni lamp"]
VASES = ["Ganga vase", "Neel vase", "Pari vase", "Usha vase", "Rani vase", "Dhara vase", "Megh vase", "Kiran vase", "Asha vase"]


def build():
    doc, ans, W, H, k = pymupdf.open(), [], 595, 842, 0
    p = doc.new_page(width=W, height=H)
    p.insert_image(pymupdf.Rect(0, 0, W, 560), stream=photo(1))
    p.insert_text((40, 640), "MAISON DECOR", fontsize=30)
    p.insert_text((40, 680), "Collection 2026", fontsize=16)
    p = doc.new_page(width=W, height=H)
    p.insert_text((40, 80), "About us", fontsize=22)
    p.insert_textbox(pymupdf.Rect(40, 110, 555, 800), "Hand-made decor from Indian workshops. " * 50, fontsize=11)
    for g in range(2):
        p = doc.new_page(width=W, height=H)
        p.insert_text((40, 50), "Table lamps", fontsize=18)
        for r in range(2):
            for c in range(2):
                x, y = 40 + c * 265, 80 + r * 370
                name, code, size = NAMES[k], f"MD-{101 + k}", (30 + k, 30 + k, 50 + k)
                p.insert_image(pymupdf.Rect(x, y, x + 245, y + 300), stream=photo(100 + k, (900, 1100)))
                p.insert_text((x, y + 318), name, fontsize=10)
                p.insert_text((x, y + 333), f"{code} · W {size[0]} × D {size[1]} × H {size[2]} cm", fontsize=8)
                ans.append({"page": doc.page_count, "code": code, "name": name, "size": dict(zip("wdh", map(float, size))), "scan": False})
                k += 1
    p = doc.new_page(width=W, height=H)
    p.insert_text((30, 30), "Vases", fontsize=18)
    for r in range(3):
        for c in range(3):
            i = r * 3 + c
            x, y = 30 + c * 185, 45 + r * 260
            p.insert_image(pymupdf.Rect(x, y, x + 170, y + 200), stream=photo(200 + i, (800, 940)))
            p.insert_text((x, y + 214), VASES[i], fontsize=9)
            p.insert_text((x, y + 227), f"VS-{201 + i}  Ø{14 + i} x H{30 + i} cm", fontsize=8)
            ans.append({"page": doc.page_count, "code": f"VS-{201 + i}", "name": VASES[i], "size": {"w": 14.0 + i, "d": 14.0 + i, "h": 30.0 + i}, "scan": False})
    p = doc.new_page(width=W, height=H)
    p.insert_image(pymupdf.Rect(40, 60, 555, 460), stream=photo(300))
    p.insert_text((40, 482), "Banyan serving tray", fontsize=12)
    p.insert_text((40, 500), "TR-310 · 60 x 40 x 5 cm", fontsize=10)
    p.insert_textbox(pymupdf.Rect(40, 520, 555, 800), "Hand-finished mango wood with brass handles. " * 8, fontsize=11)
    ans.append({"page": doc.page_count, "code": "TR-310", "name": "Banyan serving tray", "size": {"w": 60.0, "d": 40.0, "h": 5.0}, "scan": False})
    sc = Image.new("RGB", (1240, 1754), "white")
    d = ImageDraw.Draw(sc)
    for i, (x, y) in enumerate(((80, 120), (680, 120), (80, 960))):
        sc.paste(Image.open(io.BytesIO(photo(400 + i, (480, 620)))), (x, y))
        d.text((x, y + 640), f"Scan item {i + 1}  BX-{501 + i}", fill="black")
        ans.append({"page": doc.page_count + 1, "code": f"BX-{501 + i}", "name": None, "size": None, "scan": True})
    b = io.BytesIO()
    sc.save(b, "JPEG", quality=82)
    p = doc.new_page(width=W, height=H)
    p.insert_image(pymupdf.Rect(0, 0, W, H), stream=b.getvalue())
    p = doc.new_page(width=W, height=H)
    p.insert_text((40, 80), "Price list", fontsize=22)
    for r in range(30):
        p.insert_text((40, 120 + r * 22), f"MD-{100 + r}   Table lamp   Rs {4000 + r * 250}", fontsize=10)
    p = doc.new_page(width=W, height=H)
    p.insert_text((40, 400), "Contact: hello@maison.example · +91 90000 00000", fontsize=14)
    return doc.tobytes(), ans


def score(cands, ans):
    """→ recall (products found / in the key), parsed (sizes + codes right / expected), whole-page pictures on text-only pages."""
    found = parsed = expected = 0
    for a in ans:
        on = [c for c in cands if c["page"] == a["page"] and c["kind"] == "embedded" and c["status"] == "candidate"]
        if a["scan"]:
            found += 1 if len(on) >= sum(1 for x in ans if x["page"] == a["page"]) else 0
            continue
        hit = next((c for c in on if (c.get("pdf2") or {}).get("code") == a["code"]), None)
        found += bool(hit)
        expected += 3
        if hit:
            s = hit["pdf2"]
            parsed += (s.get("size") == a["size"]) + (s.get("code") == a["code"]) + (s.get("name") == a["name"])
    return {"recall": round(found / len(ans), 3), "parsed": round(parsed / expected, 3) if expected else 0, "products": len(ans), "found": found}


if __name__ == "__main__":
    data, ans = build()
    out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/fix1_catalogue.pdf"
    open(out, "wb").write(data)
    json.dump(ans, open(out.replace(".pdf", ".json"), "w"), indent=1)
    print(out, len(ans), "products")
