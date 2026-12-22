"""Deploy safety: source files optional, in-repo fallback, seed bundle hygiene, boot status, public origin (cold start itself is proven by a separate uvicorn on an empty DB — see PRD)."""
import gzip
import os
import re
import sys
import time

sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import requests
from bson import json_util
from smoke_api import call, login

from dotenv import load_dotenv

load_dotenv("/app/backend/.env")
import core  # noqa: E402

LOCAL = "http://localhost:8001"
BUNDLE = "/app/backend/seed_data/vv_seed_bundle.json.gz"


def wait_boot(tok):
    for _ in range(60):
        d = call("GET", "/boot/status", token=tok)[1]
        if d["state"] != "running":
            return d
        time.sleep(1)
    return d


def test_health_fast_and_root_alias():
    wait_boot(login("owner@vvinterio.test"))
    t0 = time.perf_counter()
    assert requests.get(f"{LOCAL}/api/health", timeout=5).json()["ok"] is True
    assert requests.get(f"{LOCAL}/health", timeout=5).json()["ok"] is True  # REL3: health also carries host / origin_ok (LIVE2)
    assert time.perf_counter() - t0 < 1


def test_source_path_fallback_and_missing():
    assert core.source_path("VV_Interior_V3_Build_Data.json")
    assert os.path.exists("/app/backend/source_data/VV_Interior_V3_Build_Data.json") and os.path.exists("/app/backend/source_data/pocket_ledger_800.csv")
    assert core.source_path("no-such-file.html") is None


def test_public_origin_prefers_request_host():
    class R:
        def __init__(self, h):
            self.headers = h
    assert core.public_origin(R({"host": "vv-interio.emergent.host", "x-forwarded-proto": "https"})) == "https://vv-interio.emergent.host"
    assert core.public_origin(R({"host": "localhost:8001"})) == (os.environ.get("PUBLIC_BASE_URL") or "").rstrip("/")


def test_boot_status_owner_only():
    d = wait_boot(login("owner@vvinterio.test"))
    assert d["state"] == "done" and any(x["step"] == "image store probe" for x in d["steps"])
    assert call("GET", "/boot/status", token=login("consultant@vvinterio.test"))[0] == 403


def test_bundle_small_and_clean():
    assert os.path.getsize(BUNDLE) < 5 * 1024 * 1024
    b = json_util.loads(gzip.open(BUNDLE, "rt", encoding="utf-8").read())
    c = b["collections"]
    for banned in ("users", "sessions", "projects", "enquiries", "visits", "outbox", "ai_calls", "helper_messages", "testimonials", "offers", "referrals", "brand", "demo_meta"):
        assert banned not in c
    assert sorted(s["name"] for s in c["sites"]) == ["Aranya Heights", "Green Meadows"]
    rx = re.compile(r"^(tscheck|test[\s_\-0-9]|test$)", re.I)
    for coll, field in (("items", "title"), ("categories", "name"), ("boards", "name"), ("layouts", "name")):
        assert not [x for x in c[coll] if rx.match(x.get(field) or "")], coll
    blob = json_util.dumps(c)
    assert '"demo": true' not in blob and '"archived": true' not in blob.lower().replace(" ", " ")
    assert all("variants" in a for a in c["assets"]) and not any("data" in v for a in c["assets"] for v in a["variants"].values())
    assert len(c["items"]) > 1500 and len(c["packages"]) > 100 and len(c["pockets_v4"]) >= 900
