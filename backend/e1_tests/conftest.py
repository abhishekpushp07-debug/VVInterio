import asyncio
from datetime import datetime, timezone
import uuid
import httpx
import pytest

BASE = "http://localhost:8001/api"
PW = __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]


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


# One event loop for the whole test session: the async Mongo client and cached locks bind to the first loop they meet, so suites that each made
# their own loop clashed when run together. asyncio.run in tests reuses it too.
LOOP = asyncio.new_event_loop()
asyncio.set_event_loop(LOOP)


def arun(coro):
    return LOOP.run_until_complete(coro)


asyncio.run = lambda coro, **kw: arun(coro)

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


UPLOADED = []


def upload(c, data, name="tscheck.png"):
    r = c.post("/studio/uploads", files={"file": (name, data, "image/png")})
    assert r.status_code == 200, r.text
    UPLOADED.append(r.json()["asset_id"])
    return r.json()


@pytest.fixture(scope="session", autouse=True)
def _private_again_after_tests():
    """Cycle 10b: test uploads marked Public must not stay Public (public website relies on audience)."""
    yield
    import os
    from pymongo import MongoClient
    from dotenv import load_dotenv
    load_dotenv("/app/backend/.env")
    if UPLOADED:
        MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]].assets.update_many({"id": {"$in": UPLOADED}}, {"$set": {"audience": "Private"}})


RUN_START = datetime.now(timezone.utc).replace(microsecond=0).isoformat()  # when this pytest run began (archive only what it made)


def pytest_sessionfinish(session):
    """Archive tscheck residue once, after ALL workers finish (QA1: a worker's teardown used to archive the other worker's live test data)."""
    if hasattr(session.config, "workerinput"):
        return
    import os
    import sys
    from pymongo import MongoClient
    from dotenv import load_dotenv
    load_dotenv("/app/backend/.env")
    sys.path.insert(0, "/app/backend")
    import archive_residue
    archive_residue.run(MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]], keep_fixtures=True, since=RUN_START)  # HRT1: only this run's residue  # BK1.12: a tester's book1_fixture link stays live


def new_cat(c, name, **kw):
    r = c.post("/studio/categories", json={"name": name, "confirm_new": True, **kw})
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture(scope="session", autouse=True)
def keep_brand():
    """REL3: a test that uploads a logo never leaves it on the real brand row — the row is put back exactly after the session."""
    from dotenv import dotenv_values
    from pymongo import MongoClient
    env = dotenv_values("/app/backend/.env")
    bdb = MongoClient(env["MONGO_URL"])[env["DB_NAME"]]
    before = bdb.brand.find_one({"id": "brand"}, {"_id": 0})
    yield
    if before:
        bdb.brand.replace_one({"id": "brand"}, before, upsert=True)


@pytest.fixture
def pdf_in_meeting_on():
    """REL3: TV book-mirror tests need MEET3 'PDF in meeting' ON (default OFF since MEET3); the setting is put back exactly after."""
    from dotenv import dotenv_values
    from pymongo import MongoClient
    env = dotenv_values("/app/backend/.env")
    s = MongoClient(env["MONGO_URL"])[env["DB_NAME"]].settings
    before = s.find_one({"id": "meet3"}, {"_id": 0})
    s.update_one({"id": "meet3"}, {"$set": {"pdf_in_meeting": True}}, upsert=True)
    yield
    if before:
        s.replace_one({"id": "meet3"}, before)
    else:
        s.delete_one({"id": "meet3"})



@pytest.fixture(scope="module", autouse=True)
def serial_shared_state(request):
    """REL3: modules that write one shared live setting (SERIAL = "meet3" | "lib1" | "tags") never run at the same time on the two xdist workers."""
    name = getattr(request.module, "SERIAL", None)
    if not name:
        yield
        return
    import fcntl
    with open(f"/tmp/e1_serial_{name}.lock", "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def _one_loop():
    """REL3: every asyncio.run in e1 shares one loop per worker; Motor binds to the loop of its first call, so mixed loops broke later modules."""
    import asyncio

    import aloop
    asyncio.run = lambda coro, **_: aloop.run(coro)


_one_loop()
