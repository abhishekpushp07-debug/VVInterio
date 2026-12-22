"""REL3: the legacy suites upload a test logo; the real brand row (logo, names, signatory) is put back exactly after the session."""

import pytest
from dotenv import dotenv_values
from pymongo import MongoClient


@pytest.fixture(scope="session", autouse=True)
def keep_brand():
    env = dotenv_values("/app/backend/.env")
    db = MongoClient(env["MONGO_URL"])[env["DB_NAME"]]
    before = db.brand.find_one({"id": "brand"}, {"_id": 0})
    yield
    if before:
        db.brand.replace_one({"id": "brand"}, before, upsert=True)


@pytest.fixture(scope="session", autouse=True)
def pdf_in_meeting_on():
    """REL3: these legacy TV / viewer checks predate MEET3 (which made 'PDF in meeting' default OFF) — ON for the session, put back exactly after."""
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
    """REL3: legacy modules that write one shared family / setting (SERIAL = "c10_3") never run at the same time on the two xdist workers."""
    name = getattr(request.module, "SERIAL", None)
    if not name:
        yield
        return
    import fcntl
    with open(f"/tmp/legacy_serial_{name}.lock", "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield
