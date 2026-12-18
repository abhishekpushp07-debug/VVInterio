import uuid
import dotenv
from pymongo import MongoClient

ENV = dotenv.dotenv_values("/app/backend/.env")
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
BASE = "http://localhost:8001/api"


def uid():
    return uuid.uuid4().hex[:6]


def cats(c):
    return c.get("/tags?group=categories").json()["groups"][0]["tags"]


def rooms(c):
    return c.get("/tags?group=rooms").json()["groups"][0]["tags"]


def room_id(c, name):
    return next(t["id"] for t in rooms(c) if t["name"].lower().startswith(name.lower()))


def add_cat(c, name, room_names=("Living",)):
    r = c.post("/tags", json={"group": "categories", "name": name, "rooms": [room_id(c, n) for n in room_names]})
    assert r.status_code == 200, r.text
    return r.json()


def usage(tid, n, tag):
    DB.tag_usage.insert_many([{"kind": "tscheck", "ref_id": f"tscheck-{tag}-{i}", "field": "category", "value": "x", "tag_id": tid} for i in range(n)])


def drop_usage(tag):
    DB.tag_usage.delete_many({"kind": "tscheck", "ref_id": {"$regex": f"^tscheck-{tag}-"}})


def archive(c, tid):
    c.post(f"/tags/{tid}/delete", json={"untag": True})
