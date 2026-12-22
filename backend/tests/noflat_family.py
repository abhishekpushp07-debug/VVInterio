"""REL3: a throwaway family with no flat (the hard-coded one was deleted); removed by exact id afterwards."""
import os
import random

import requests
from dotenv import dotenv_values
from pymongo import MongoClient


def make(base, token):
    r = requests.post(f"{base}/api/families", headers={"Authorization": f"Bearer {token}"}, timeout=60,
                      json={"name": "tscheck FIT1 noflat family", "mobile": f"9{random.SystemRandom().randint(100000000, 999999999)}"})
    assert r.status_code == 200, r.text
    return r.json()["id"]


def drop(fid):
    env = {**dotenv_values("/app/backend/.env"), **os.environ}
    MongoClient(env["MONGO_URL"])[env["DB_NAME"]].projects.delete_one({"id": fid, "name": "tscheck FIT1 noflat family"})
