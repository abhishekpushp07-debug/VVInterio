"""FIX1 fixture: 'uitest FIX1' — Olive 101 → Model 101 with 3 spaces (Living room 1 pattern, Kitchen 3, Study 0), a walkthrough link,
Living room · Sofa with 2 products (one hearted by 'uitest FIX1 family'), and the answer-key catalogue read into Living room · Sofa.
  cd /app/backend && python e1_tests/uitest_fix1_fixture.py        → resets, prints ids
  cd /app/backend && python e1_tests/uitest_fix1_fixture.py --drop → removes it"""
import json
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_audit1_fixture import files  # noqa: E402
from uitest_card1_fixture import drop  # noqa: E402
from uitest_pre5_fixture import heart  # noqa: E402

NAME = "uitest FIX1"


def make(name=NAME, family=True, catalogue=True, complex=True):
    o = client_for("owner@vvinterio.test")
    p = o.post("/vv/projects", json={"name": name}).json()
    tw = {t["name"]: t["id"] for t in p["towers"]}
    o.post(f"/vv/towers/{tw['Olive']}/paste", json={"text": "101\n102"})
    fl = {x["code"]: x["id"] for f in o.get(f"/vv/towers/{tw['Olive']}").json()["floors"] for x in f["flats"]}
    m = o.post(f"/vv/towers/{tw['Olive']}/models", json={"ref_unit_id": fl["101"]}).json()
    m = o.put(f"/vv/models/{m['id']}/spaces", json={"spaces": [{"name": n} for n in ("Living room", "Kitchen", "Study")]}).json()
    sp = {s["name"]: s["id"] for s in m["spaces"]}
    o.post(f"/vv/models/{m['id']}/spaces/{sp['Living room']}/patterns", files=files(1, 8100))
    o.post(f"/vv/models/{m['id']}/spaces/{sp['Kitchen']}/patterns", files=files(3, 8110))
    o.put(f"/vv/models/{m['id']}/walkthrough", json={"url": "https://vv-interio-olive.quick-hare-6379.chatgpt.site/", "default_mode": "auto_walk"})
    cat = {c["name"]: c["id"] for c in o.post(f"/vv/models/{m['id']}/spaces/{sp['Living room']}/categories", json={"names": ["Sofa"]}).json()["categories"]}
    prods = o.post(f"/vv/categories/{cat['Sofa']}/products", files=files(2, 8200, (1200, 900))).json()
    out = {"project": p["project"]["id"], "tower": tw["Olive"], "model": m["id"], "flats": fl, "spaces": sp, "sofa": cat["Sofa"],
           "products": [x["id"] for x in (prods.get("items") or prods.get("products") or [])]}
    if family:
        f = o.post("/families", json={"name": f"{name} family", "mobile": f"9{random.SystemRandom().randint(100000000, 999999999)}", "unit_id": fl["101"], "consent": True}).json()
        s = o.post(f"/families/{f['id']}/present").json()
        d = o.get(f"/card1/{s['id']}/inspo", params={"space": sp["Living room"]}).json()
        card = next(r for r in d["space"]["categories"] if r["name"] == "Sofa")["cards"][0]
        heart(o, s["id"], card, [sp["Living room"]])
        out.update(family=f["id"], session=s["id"], hearted=card["key"].split(":", 1)[-1])
    if catalogue:
        from fix1_catalogue import build
        data, _ = build()
        j = o.post(f"/vv/models/{m['id']}/pdfs", data={"target": "products", "space_id": sp["Living room"], "cat_id": cat["Sofa"]},
                   files={"file": ("fix1-catalogue.pdf", data, "application/pdf")}).json()
        jid = j.get("id") or j.get("job", {}).get("id")
        for _ in range(60):
            if next((x for x in o.get(f"/vv/models/{m['id']}/pdfs").json()["pdfs"] if x["id"] == jid), {}).get("status") in ("done", "failed"):
                break
            time.sleep(3)
        out["pdf"] = jid
    if complex:  # PDF power-up: scanned + collage + multi-column + rotated + sideways scan + mosaic + tinted scan
        from fix1_complex import build as build2
        data, _ = build2()
        j = o.post(f"/vv/models/{m['id']}/pdfs", data={"target": "sort", "space_id": sp["Living room"]}, files={"file": ("fix1-complex.pdf", data, "application/pdf")}).json()
        for _ in range(80):
            if next((x for x in o.get(f"/vv/models/{m['id']}/pdfs").json()["pdfs"] if x["id"] == j["id"]), {}).get("status") in ("done", "failed"):
                break
            time.sleep(3)
        out["complex"] = j["id"]
    return out


if __name__ == "__main__":
    drop(NAME)
    print(json.dumps({"dropped": NAME}) if "--drop" in sys.argv else json.dumps(make(), indent=1))
