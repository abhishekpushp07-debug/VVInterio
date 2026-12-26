"""BOOK3 review sheet: make the fixture version's PDF through the profile flow (MEET3 POST → poll → in-app download), time it, then a contact
sheet of every page. Run: python e1_tests/book3_sheet.py before|after"""
import json
import os
import subprocess
import sys
import tempfile
import time

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402

FX = json.load(open("/app/memory/product/book3/fixture.json"))
DIR = "/app/memory/product/book3"


def make_pdf(o):
    fid, vid = FX["family"], FX["version"]
    t = time.perf_counter()
    r = o.post(f"/meet3/families/{fid}/versions/{vid}/pdf")
    assert r.status_code == 200, r.text[:300]
    while True:
        row = next(x for x in o.get(f"/meet3/families/{fid}/confirmed").json()["rows"] if x["id"] == vid)
        if row["pdf"] != "making":
            break
        assert time.perf_counter() - t < 240, "timed out"
        time.sleep(1)
    took = time.perf_counter() - t
    assert row["pdf"] == "ready", row
    rev = row["revisions"][-1]["rev"]
    data = o.get(f"/meet3/families/{fid}/versions/{vid}/pdf/{rev}", timeout=120).content
    return data, took, rev


def sheet(data, out, title):
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "b.pdf")
        open(p, "wb").write(data)
        subprocess.run(["pdftoppm", "-r", "30", "-jpeg", p, os.path.join(d, "pg")], check=True)
        pages = sorted(f for f in os.listdir(d) if f.startswith("pg"))
        ims = [Image.open(os.path.join(d, f)).convert("RGB") for f in pages]
    tw = 330
    th = int(tw * ims[0].height / ims[0].width)
    cols = 6
    rows = (len(ims) + cols - 1) // cols
    gap, head = 18, 70
    W, H = cols * tw + (cols + 1) * gap, head + rows * (th + gap + 18) + gap
    s = Image.new("RGB", (W, H), (236, 232, 224))
    dr = ImageDraw.Draw(s)
    try:
        f1 = ImageFont.truetype("/usr/share/fonts/truetype/freefont/FreeSerif.ttf", 30)
        f2 = ImageFont.truetype("/usr/share/fonts/truetype/freefont/FreeSans.ttf", 14)
    except Exception:  # noqa: BLE001
        f1 = f2 = ImageFont.load_default()
    dr.text((gap, 18), title, fill=(30, 26, 22), font=f1)
    for i, im in enumerate(ims):
        x, y = gap + (i % cols) * (tw + gap), head + (i // cols) * (th + gap + 18)
        s.paste(im.resize((tw, th), Image.LANCZOS), (x, y))
        dr.text((x, y + th + 2), f"p{i + 1}", fill=(90, 80, 70), font=f2)
    s.save(out, "PNG", optimize=True)
    return len(ims)


if __name__ == "__main__":
    which = sys.argv[1]
    o = client_for("owner@vvinterio.test")
    data, took, rev = make_pdf(o)
    open(f"/tmp/book3_{which}.pdf", "wb").write(data)
    n = sheet(data, f"{DIR}/{which}_sheet.png", f"BOOK3 {which} · uitest BOOK3 (8 rooms) · r{rev} · {len(data) / 1e6:.1f} MB · built in {took:.0f} s")
    print(json.dumps({"which": which, "rev": rev, "pages": n, "mb": round(len(data) / 1e6, 2), "seconds": round(took, 1), "pdf": f"/tmp/book3_{which}.pdf"}))
