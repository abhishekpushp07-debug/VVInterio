"""Iteration 16: inspect the UI-confirmed v2 Selection PDF + public estimate PDF. Usage: python check_iter16_pdfs.py FID"""
import hashlib
import sys
import urllib.request

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests")
import pymupdf
from smoke_api import A, call, login

fid = sys.argv[1]
C = login("consultant@vvinterio.test")
rv = call("GET", f"/families/{fid}/review", token=C)[1]
v = rv["versions"][-1]
print("version", v["ref"], v["template_version"])
r = urllib.request.urlopen(urllib.request.Request(A + f"/families/{fid}/selections/{v['ref']}/pdf", headers={"Authorization": "Bearer " + C, "User-Agent": "x"}), timeout=90)
d = r.read()
print("hash ok", hashlib.sha256(d).hexdigest() == v["pdf_hash"], "pages", len(pymupdf.open("pdf", d)))
doc = pymupdf.open("pdf", d)
txt = "\n".join(p.get_text() for p in doc)
print("remarks in pdf", "TEST remarks iter16" in txt, "family on cover", "TEST P7 UI15" in doc[0].get_text())
for bad in ("budget", "staff", "supplier", "cost price"):
    print("forbidden", bad, bad in txt.lower())
print("cover images", len(doc[0].get_images()), "cover text:", doc[0].get_text()[:200].replace("\n", " | "))
doc[0].get_pixmap(dpi=60).save("/tmp/i16_cover.png")
doc[1].get_pixmap(dpi=60).save("/tmp/i16_p2.png")
doc[len(doc) - 1].get_pixmap(dpi=60).save("/tmp/i16_last.png")
e = urllib.request.urlopen(urllib.request.Request(A + "/public/estimates/Xaku9XOC_fva7ieOJq0A6kUg/pdf", headers={"User-Agent": "x"}), timeout=90).read()
ed = pymupdf.open("pdf", e)
print("estimate pdf page1 images", len(ed[0].get_images()))
ed[0].get_pixmap(dpi=50).save("/tmp/i16_est.png")
