# Iteration-3 API checks for EXIF orientation of derivatives, Office-only preview, per-theme labels
import io, json, os
import requests
from PIL import Image

API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
S = json.load(open("/tmp/iter3_ui.json"))
d = requests.Session()
d.headers["Authorization"] = "Bearer " + d.post(f"{API}/auth/login", json={"email": "designer@vvinterio.test", "password": __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]}).json()["token"]

des = d.get(f"{API}/studio/designs/{S['design']}").json()
for im in des["images"]:
    for v in ("card", "large"):
        b = d.get(f"{API}/media/{im['asset_id']}/{v}").content
        pic = Image.open(io.BytesIO(b)).convert("RGB")
        w, h = pic.size
        top = pic.getpixel((w // 2, 5)); bottom = pic.getpixel((w // 2, h - 5)); left = pic.getpixel((5, h // 2))
        print(im["role"], v, pic.size, "top", top, "left", left, "upright_ok", h > w and top[0] > 150 and top[1] < 80)

for seg in ("Home", "Office"):
    for theme in ("modern", "royal"):
        pv = d.get(f"{API}/client/preview", params={"theme": theme, "segment": seg}).json()
        labels = {c["id"]: c["label"] for c in pv["categories"]}
        print(seg, theme, "office_cat:", labels.get(S["cat"]), "home_cat:", labels.get(S["home_cat"]))

cat = d.get(f"{API}/studio/categories/{S['cat']}").json()
body = {k: cat[k] for k in ("name", "parent_id", "aliases", "icon", "choice_type", "segment", "supply", "units", "depends_on", "excludes", "placements")}
for p in body["placements"]:
    if p["theme"] == "royal":
        p["label"] = "Floating lantern island"
r = d.put(f"{API}/studio/categories/{S['cat']}", json=body)
print("PUT", r.status_code)
for theme in ("modern", "royal"):
    pv = d.get(f"{API}/client/preview", params={"theme": theme, "segment": "Office"}).json()
    print("after label change", theme, {c["id"]: c["label"] for c in pv["categories"]}.get(S["cat"]))
