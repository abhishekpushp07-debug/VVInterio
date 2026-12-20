# GAL1 helper: read-only lookup of a VV family's keys and some non-VV families with flats
import os
import asyncio
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
load_dotenv("/app/backend/.env")
db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


async def main():
    f = await db.projects.find_one({"id": "9db140579285"}, {"_id": 0})
    print({k: v for k, v in f.items() if not isinstance(v, (list, dict))})
    print("flat0", {k: v for k, v in (f.get("flats") or [{}])[0].items() if not isinstance(v, (list, dict))})
    n = 0
    async for x in db.projects.find({"kind": "family", "archived": False, "flats.0": {"$exists": True}}, {"_id": 0, "id": 1, "name": 1, "flats": 1, "project_scope": 1}).sort("created_at", -1).limit(400):
        uid = x["flats"][0].get("unit_id")
        u = uid and await db.units.find_one({"id": uid}, {"_id": 0, "id": 1})
        if not u:
            print("non-vv flat", x["id"], x["name"], x.get("project_scope"), {k: v for k, v in x["flats"][0].items() if not isinstance(v, (list, dict))})
            n += 1
        if n > 3:
            break
    print("done")
    async for x in db.projects.find({"kind": "family", "project_scope": None, "archived": False, "flats.0": {"$exists": True}}, {"_id": 0, "id": 1, "name": 1, "status": 1}).sort("created_at", -1).limit(6):
        print("non-vv", x)
        n += 1

asyncio.run(main())
