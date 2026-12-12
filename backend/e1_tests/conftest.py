import uuid
import httpx
import pytest

BASE = "http://localhost:8001/api"
PW = "VVstudio#2026"


def login(email, pw=PW):
    r = httpx.post(f"{BASE}/auth/login", json={"email": email, "password": pw}, timeout=30)
    return r


def client_for(email, pw=PW):
    r = login(email, pw)
    assert r.status_code == 200, r.text
    return httpx.Client(base_url=BASE, headers={"Authorization": f"Bearer {r.json()['token']}"}, timeout=120)


@pytest.fixture(scope="session")
def owner():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="session")
def consultant():
    return client_for("consultant@vvinterio.test")


@pytest.fixture
def suffix():
    return uuid.uuid4().hex[:8]


import io as _io
import random as _random


@pytest.fixture(scope="session")
def designer():
    return client_for("designer@vvinterio.test")


@pytest.fixture(scope="session")
def publisher():
    return client_for("publisher@vvinterio.test")


@pytest.fixture(scope="session")
def estimator():
    return client_for("estimator@vvinterio.test")


def png_bytes(w=40, h=30, seed=None):
    from PIL import Image
    rnd = _random.Random(seed)
    im = Image.new("RGB", (w, h), (rnd.randint(0, 255), rnd.randint(0, 255), rnd.randint(0, 255)))
    im.putpixel((rnd.randint(0, w - 1), rnd.randint(0, h - 1)), (rnd.randint(0, 255), 1, 2))
    b = _io.BytesIO(); im.save(b, "PNG"); return b.getvalue()


def upload(c, data, name="tscheck.png"):
    r = c.post("/studio/uploads", files={"file": (name, data, "image/png")})
    assert r.status_code == 200, r.text
    return r.json()


def new_cat(c, name, **kw):
    r = c.post("/studio/categories", json={"name": name, "confirm_new": True, **kw})
    assert r.status_code == 200, r.text
    return r.json()
