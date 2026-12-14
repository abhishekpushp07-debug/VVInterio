# Setup TEST data for iteration-3 UI checks (variants, captions/alt, portrait/EXIF, Office-only, per-theme labels)
import io, json, os, uuid
import requests
from PIL import Image

API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
PW = __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
RUN = uuid.uuid4().hex[:5]


def sess(e):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": e, "password": PW}, timeout=60)
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


d, p = sess("designer@vvinterio.test"), sess("publisher@vvinterio.test")


def up(data, name, mime):
    r = d.post(f"{API}/studio/uploads", files={"file": (name, data, mime)}, timeout=60)
    assert r.status_code == 200, r.text
    a = r.json()["asset_id"]
    assert d.patch(f"{API}/studio/assets/{a}", json={"rights": "Own photo", "audience": "Showroom"}).status_code == 200
    return r.json()


def portrait():
    im = Image.new("RGB", (600, 900), (200, 180, 150))
    for y in range(0, 120):
        for x in range(600):
            im.putpixel((x, y), (200, 20, 20))  # red band at TOP
    b = io.BytesIO(); im.save(b, "PNG"); return b.getvalue()


def exif_jpeg():
    # stored landscape 900x600 with red band on the LEFT; EXIF orientation 6 (rotate 90 CW) -> upright 600x900 with red band at TOP
    im = Image.new("RGB", (900, 600), (150, 180, 200))
    for x in range(0, 120):
        for y in range(600):
            im.putpixel((x, y), (200, 20, 20))
    ex = Image.Exif(); ex[0x0112] = 6
    b = io.BytesIO(); im.save(b, "JPEG", exif=ex.tobytes(), quality=90); return b.getvalue()


u1, u2 = up(portrait(), f"TEST_portrait_{RUN}.png", "image/png"), up(exif_jpeg(), f"TEST_exif_{RUN}.jpg", "image/jpeg")
print("portrait dims", u1["width"], u1["height"], "exif dims", u2["width"], u2["height"])
cat = d.post(f"{API}/studio/categories", json={"name": f"TEST_P3 Office Pods {RUN}", "confirm_new": True, "segment": "Office",
             "placements": [{"theme": "modern", "label": f"Modern Pods {RUN}"}, {"theme": "royal", "label": f"Royal Pods {RUN}"}]}).json()
home = d.post(f"{API}/studio/categories", json={"name": f"TEST_P3 Home Nooks {RUN}", "confirm_new": True, "segment": "Home",
              "placements": [{"theme": "modern"}]}).json()
out = {"run": RUN, "cat": cat["id"], "home_cat": home["id"]}
for c, key in ((cat, "design"), (home, "home_design")):
    ds = d.post(f"{API}/studio/designs", json={"category_id": c["id"], "title": f"TEST_P3 {key} {RUN}",
                 "views": [{"asset_id": u1["asset_id"], "role": "Hero"}, {"asset_id": u2["asset_id"], "role": "Detail"}]}).json()
    d.patch(f"{API}/studio/designs/{ds['key']}", json={"form": "TEST form"})
    for t in ("modern", "royal"):
        r = p.post(f"{API}/library/items/{ds['key']}/approve", json={"theme": t})
        assert r.status_code == 200, r.text
    out[key] = ds["key"]
json.dump(out, open("/tmp/iter3_ui.json", "w"))
print(out)
