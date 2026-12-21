"""LIB1-LIVE: the live reader + the REL3 results bundle. Everything paid runs against a THROWAWAY database with the AI replaced by a test double
(0 paid calls); the main database is never written by these tests except one harmless queue row for the refusal check."""
import json
import os
import subprocess
import sys

import httpx
from pymongo import MongoClient

_E = __import__("dotenv").dotenv_values("/app/backend/.env")
cli = MongoClient(_E["MONGO_URL"])
db = cli[_E["DB_NAME"]]
HERE = os.path.dirname(os.path.abspath(__file__))


def run(args, **env):
    e = {**os.environ, **_E, "VV_FAKE_STORE": "1", "PYTHONPATH": "/app/backend", **env}
    e.pop("EMERGENT_LLM_KEY", None)
    r = subprocess.run([sys.executable, *args], cwd=HERE, env=e, capture_output=True, text=True, timeout=260)
    assert r.returncode == 0, r.stderr[-3000:]
    return r.stdout.strip().splitlines()[-1]


def test_live_reader_cap_queue_switch_and_bundle_round_trip(tmp_path):
    a, b = "vvtest_lib1live_a", "vvtest_lib1live_b"
    for n in (a, b):
        cli.drop_database(n)
    try:
        out = tmp_path / "bundle.json"
        r = json.loads(run(["lib1live_sim.py", "live", str(out)], DB_NAME=a))
        assert r["month_start_ist"] == "2026-12-31T18:30:00+00:00"  # 1 Jan 00:30 IST is already January
        assert r["ingest"]["queued"] == 2  # one board picture (read once, as a board) + one library image
        assert r["off"] == ["queued"] and r["calls_off"] == 0  # switch off: nothing read, nothing dropped
        assert r["on"] == ["done", "done"] and r["calls_on"].count("lib1_live_board") == 1 and r["calls_on"].count("lib1_live_verify") == 4
        assert r["board"] == {"flag": None, "items": ["Sapphire velvet sofa", "Oak coffee table", "Rattan pendant"], "seen": 1}
        assert r["crops"] == 4 and r["woa"] >= 1 and r["image_ai"] == 1
        assert "lib1:lights" not in r["woa_families"] and r["waiting"] == ["lib1:lights"]  # pocket 0: a new aisle below 6 cards stays hidden
        assert r["waiting_at_5"] == 5 and r["lights_visible"] == 7 and r["waiting_after"] == 0  # at 6+ the aisle appears with all its cards
        assert r["capped"] == ["queued"] and r["calls_capped"] == 0 and r["queue_after_cap"] == "queued"  # past ₹200: queued, never dropped
        assert r["status"]["warning"] and r["status"]["capped"] and r["status"]["queue"]["queued"] >= 1
        assert r["read_now"] == "done" == r["after_read_now"]  # the Owner's Read now goes past the cap
        r = json.loads(run(["lib1live_sim.py", "bundle", str(out)], DB_NAME=b))
        assert r["dry"]["dry_run"] and r["dry_wrote"] == 0  # dry run writes nothing
        assert r["apply"]["applied"] == r["dry"]["decisions_to_copy"] >= 1
        assert r["run"] == ["transferred", "transferred"] and r["calls"] == 0  # read in "preview" → never re-read on "live"
        assert r["board_transferred"] == ["Sapphire velvet sofa", "Oak coffee table", "Rattan pendant"] and r["crops"] == 4
        assert r["undo"]["restored"] == r["apply"]["applied"] and r["undo_exact_for_imported_rows"] and r["staged_left"] == 0
    finally:
        for n in (a, b):
            cli.drop_database(n)


def test_switch_on_live_only_after_bundle_import():
    code = "import asyncio, paid_ai; print(asyncio.run(paid_ai.switches())['lib1_live'])"
    live = {"DB_NAME": "vvtest_lib1live_sw", "APP_URL": "https://b2bpe.com", "PUBLIC_BASE_URL": "https://b2bpe.com"}
    cli.drop_database("vvtest_lib1live_sw")
    assert run(["-c", code], **live) == "False"  # deploy: a fresh live never re-reads what preview already read
    cli["vvtest_lib1live_sw"].settings.insert_one({"id": "lib1_bundle_imported", "batch": "b-test"})
    assert run(["-c", code], **live) == "True"  # after the preview bundle import
    assert run(["-c", code], DB_NAME="vvtest_lib1live_sw") == "False"  # preview
    cli.drop_database("vvtest_lib1live_sw")


def test_production_boot_without_torch_or_open_clip():
    code = ("import sys\nfor m in ('torch', 'open_clip', 'torchvision'): sys.modules[m] = None\n"
            "import server, lib1, lib1_live, lib1_bundle, woa_lib1, lib1_gates_free\nprint('ok', 'torch' in sys.modules and sys.modules['torch'] is not None)")
    assert run(["-c", code], DB_NAME="vvtest_lib1live_boot") == "ok False"
    cli.drop_database("vvtest_lib1live_boot")


def test_reader_refuses_test_requests_and_spend_shows_in_ai_overview():
    tok = httpx.post("http://localhost:8001/api/auth/login", json={"email": "owner@vvinterio.test", "password": _E["SEED_STAFF_PASSWORD"]}).json()["token"]
    h = {"Authorization": f"Bearer {tok}", "x-vv-test": "tscheck"}
    db.lib1_live_queue.insert_one({"id": "tscheckq0001", "key": "image:tscheck-none", "kind": "image", "inv_id": "tscheck-none", "status": "queued", "at": "2026-12-20T00:00:00+00:00"})
    try:
        r = httpx.post("http://localhost:8001/api/lib1/live/read-now/tscheckq0001", headers=h)
        assert r.status_code == 409  # never in a test request
        s = httpx.get("http://localhost:8001/api/lib1/live/status", headers=h).json()
        assert s["cap_inr"] == 200 and s["warn_inr"] == 160 and s["on"] is False  # preview: OFF by default
        ov = httpx.get("http://localhost:8001/api/paid-ai/overview", headers=h)
        assert ov.status_code == 200
        row = next(f for f in ov.json()["features"] if f.get("feature") == "lib1_live" or f.get("key") == "lib1_live")
        assert "₹200" in json.dumps(row, ensure_ascii=False) and "lib1" in json.dumps(ov.json())
    finally:
        db.lib1_live_queue.delete_one({"id": "tscheckq0001"})
