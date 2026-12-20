import io, httpx
from PIL import Image
API = "http://localhost:8001/api"
SID = "427789417107"  # uitest INSP5 cls session (read-only)

def _h():
    r = httpx.post(f"{API}/auth/login", json={"email": "consultant@vvinterio.test", "password": "VVstudio#2026"})
    assert r.status_code == 200
    return {"Authorization": "Bearer " + r.json()["token"]}

def test_woa_cards_are_thumbnails_and_w_resizes():
    h = _h()
    r = httpx.get(f"{API}/card1/{SID}/woa", headers=h, timeout=60)
    assert r.status_code == 200 and r.json()["vv"] is True
    cards = [c for g in r.json()["groups"] for c in g["cards"]][:20]
    assert cards and all("/original" not in c["img"] for c in cards)
    names = [g["name"] for g in r.json()["groups"]]
    assert sum(n in ("Sofa", "Sofas & Sectionals") for n in names) == 1
    img = next(c["img"] for c in cards if c["img"].startswith("/api/media/"))
    big = httpx.get(f"http://localhost:8001{img}", headers=h)
    small = httpx.get(f"http://localhost:8001{img}?w=480", headers=h)
    assert big.status_code == 200 and small.status_code == 200
    assert Image.open(io.BytesIO(small.content)).size[0] <= 480
