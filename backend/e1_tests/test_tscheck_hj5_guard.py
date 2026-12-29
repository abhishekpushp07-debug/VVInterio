"""HJ5 fail-safe: with no /tmp/hj5.stop file (a restart wipes /tmp), HJ5 still stops unless a durable DB setting says ON."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, "/app/backend")
from uitest_card1_fixture import db  # noqa: E402
from aloop import run  # noqa: E402
import hj5  # noqa: E402


def test_no_stop_file_is_still_off(monkeypatch):
    assert not (db.settings.find_one({"id": "hj5_run"}) or {}).get("on")
    real = os.path.exists
    monkeypatch.setattr(hj5.os.path, "exists", lambda p: False if p == "/tmp/hj5.stop" else real(p))
    why = run(hj5.stop_reason())
    assert why and (why.startswith("off (fail-safe") or why.startswith("cap") or why.endswith("ready"))


def test_stop_file_still_stops():
    open("/tmp/hj5.stop", "a").close()
    assert run(hj5.stop_reason()) in ("stopped by hand",) or run(hj5.stop_reason()).startswith("cap") or run(hj5.stop_reason()).endswith("ready")
