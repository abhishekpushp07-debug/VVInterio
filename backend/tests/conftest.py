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


def _first_before(name, read):
    """REL3: with two xdist workers the second one used to record the first one's ON as 'before' and put it back — the earliest worker's value wins."""
    import json
    import os
    path = f"/tmp/legacy_before_{name}.json"
    import time
    if os.path.exists(path) and time.time() - os.path.getmtime(path) > 3 * 3600:  # a killed session's file is not trusted
        os.remove(path)
    before = read()
    tmp = f"{path}.{os.getpid()}"
    with open(tmp, "w") as f:
        json.dump(before, f, default=str)
    try:
        os.link(tmp, path)  # atomic: only the first worker's complete file becomes the shared one
        return before
    except FileExistsError:
        return json.load(open(path))
    finally:
        os.remove(tmp)


@pytest.fixture(scope="session", autouse=True)
def pdf_in_meeting_on():
    """REL3: these legacy TV / viewer checks predate MEET3 (which made 'PDF in meeting' default OFF) — ON for the session, put back exactly after."""
    env = dotenv_values("/app/backend/.env")
    s = MongoClient(env["MONGO_URL"])[env["DB_NAME"]].settings
    before = _first_before("meet3", lambda: s.find_one({"id": "meet3"}, {"_id": 0}))
    s.update_one({"id": "meet3"}, {"$set": {"pdf_in_meeting": True}}, upsert=True)
    yield
    if before:
        s.replace_one({"id": "meet3"}, before)
    else:
        s.delete_one({"id": "meet3"})
    __import__("os").path.exists("/tmp/legacy_before_meet3.json") and __import__("os").remove("/tmp/legacy_before_meet3.json")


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
