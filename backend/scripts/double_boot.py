"""Deploy proof: two servers boot together on an empty scratch DB (then a 2nd boot) — health fast, no duplicate ids, 2nd boot adds nothing.
python scripts/double_boot.py  → prints a JSON summary (scratch DB dropped at the end)"""
import json
import os
import subprocess
import sys
import time
import urllib.request

from dotenv import dotenv_values
from pymongo import MongoClient

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = dotenv_values(os.path.join(HERE, ".env"))
NAME = "vv_double_boot_scratch"
COLLS = ["layouts", "layout_revs", "plan_files", "eng0_pictures", "fit_cards", "fit_cur", "fit_flat", "pictures", "packages", "fit_layouts", "fit_rooms", "users", "boards", "assets"]


def boot(ports):
    env = {**os.environ, "DB_NAME": NAME}
    ps = [subprocess.Popen([sys.executable, "-m", "uvicorn", "server:app", "--host", "127.0.0.1", "--port", str(p)], cwd=HERE, env=env,
                           stdout=open(f"/tmp/dboot_{p}.log", "w"), stderr=subprocess.STDOUT) for p in ports]
    t0, ok = time.time(), {}
    while time.time() - t0 < 120 and len(ok) < len(ports):
        for p in ports:
            if p not in ok:
                try:
                    if urllib.request.urlopen(f"http://127.0.0.1:{p}/api/health", timeout=2).status == 200:
                        ok[p] = round(time.time() - t0, 1)
                except Exception:
                    pass
        time.sleep(0.5)
    time.sleep(60)  # let the add-only boot steps finish
    for x in ps:
        x.terminate()
    for x in ps:
        x.wait(20)
    errs = sum(open(f"/tmp/dboot_{p}.log").read().count("Traceback") for p in ports)
    return ok, errs


def counts(db):
    out, dup = {}, {}
    for c in COLLS:
        out[c] = db[c].count_documents({})
        d = list(db[c].aggregate([{"$match": {"id": {"$exists": True}}}, {"$group": {"_id": "$id", "n": {"$sum": 1}}}, {"$match": {"n": {"$gt": 1}}}, {"$count": "d"}]))
        dup[c] = d[0]["d"] if d else 0
    return out, dup


def main():
    cl = MongoClient(E["MONGO_URL"])
    cl.drop_database(NAME)
    health1, err1 = boot([8031, 8032])
    c1, d1 = counts(cl[NAME])
    health2, err2 = boot([8033])
    c2, d2 = counts(cl[NAME])
    cl.drop_database(NAME)
    print(json.dumps({"boot1_health_s": health1, "boot1_tracebacks": err1, "duplicates": {k: v for k, v in d1.items() if v}, "counts": c1,
                      "boot2_health_s": health2, "boot2_tracebacks": err2, "boot2_changed": {k: c2[k] - c1[k] for k in c1 if c2[k] != c1[k]},
                      "boot2_duplicates": {k: v for k, v in d2.items() if v}}, indent=1))


if __name__ == "__main__":
    main()
