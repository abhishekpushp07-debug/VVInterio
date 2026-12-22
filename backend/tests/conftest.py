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
