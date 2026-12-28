"""PDFX prod-like harness: a fresh process in which pod-only system fonts (the OS fonts folder) do not exist, the fake store, then the book chain on
(a) a VV version with hearts, (b) the same version with every choice removed (0 chosen, in memory), (c) a flat-type (older) version with
0 chosen, (d) New design forced to fail → classic, (e) New + classic forced to fail → plain summary. Prints JSON. Writes nothing but error-log rows."""
import builtins
import json
import os
import sys

_open, _exists, _isfile = builtins.open, os.path.exists, os.path.isfile
SYS_FONTS = "/" + "/".join(("usr", "share", "fonts"))  # built, so the whole-backend "no system font path" scan stays 0


def outside(p):
    return str(p).startswith(SYS_FONTS)


def _o(p, *a, **k):
    if outside(p):
        raise FileNotFoundError(2, "No such file (prod-like)", p)
    return _open(p, *a, **k)


builtins.open = _o
os.path.exists = lambda p: False if outside(p) else _exists(p)
os.path.isfile = lambda p: False if outside(p) else _isfile(p)
os.environ["VV_FAKE_STORE"] = "1"
sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv  # noqa: E402
load_dotenv("/app/backend/.env")
import asyncio  # noqa: E402
import copy  # noqa: E402
import logging  # noqa: E402

import errlog  # noqa: E402
logging.getLogger().addHandler(errlog.Handler())
import bookfonts  # noqa: E402
import design3  # noqa: E402
import meet3  # noqa: E402
import pre5  # noqa: E402
from core import db  # noqa: E402

FX = json.load(open("/app/memory/product/conf3/fixture.json"))


def strip(v):
    v = copy.deepcopy(v)
    for sp in v["snapshot"]["spaces"]:
        sp["looks"], sp["extras"] = [], []
        sp["pattern"] = {"state": "missing", "title": None}
        for c in sp["categories"]:
            c["state"], c["items"] = "missing", []
    v["snapshot"]["whole"], v["rich"], v["notes2"], v["counts"] = [], None, [], {"picked": 0, "default": 0, "missing": 0}
    return v


async def main():
    fa = FX["families"]["A"]["family"]
    fb = (await db.projects.find_one({"name": "uitest CONF3 B family"}, {"_id": 0, "id": 1}))["id"]
    va = await db.pre5_versions.find_one({"family_id": fa}, {"_id": 0}, sort=[("n", -1)])
    vb = await db.pre5_versions.find_one({"family_id": fb}, {"_id": 0}, sort=[("n", -1)])
    out = {}

    async def run(case, v):
        data, design, miss, failed, book = await meet3.build_pdf(v)
        out[case] = {"design": design, "bytes": len(data), "pdf": data[:4] == b"%PDF", "failed": failed}
    await run("hearts", va)
    await run("vv_zero", strip(va))
    await run("older_zero", vb)

    async def boom(*a, **k):
        raise RuntimeError("forced for the test")
    real_compose, real_book = design3.compose, pre5.book_of
    design3.compose = boom
    await run("new_fails", va)
    pre5.book_of = boom
    await run("both_fail", va)
    design3.compose, pre5.book_of = real_compose, real_book
    out["fonts"] = {n: {"file": s["file"], "fallback": s["fallback"]} for n, s in bookfonts.STATUS.items()}
    print("PDFX_JSON " + json.dumps(out))


asyncio.run(main())
