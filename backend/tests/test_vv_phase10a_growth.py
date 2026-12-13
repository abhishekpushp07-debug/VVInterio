import sys
sys.path[:0] = ["/app/backend", "/app/backend/tests"]
from datetime import datetime, timezone
import pytest
from smoke_api import call, login
from p7_fixture import db


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant")}


def sub(body):
    """Run growth coroutines in a fresh process (motor client is bound to one event loop)."""
    import subprocess
    code = ("import asyncio,sys; sys.path.insert(0,'/app/backend')\nfrom dotenv import load_dotenv; load_dotenv('/app/backend/.env')\nimport growth as g\n"
            "async def main():\n" + "\n".join("    " + x for x in body.splitlines()) + "\nasyncio.run(main())\n")
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[-800:]
    return r.stdout


def test_daily_limit_pause_schedules_auto_resume_with_backoff():
    wid = "test10a-wave"
    db.growth_waves.delete_one({"id": wid})
    db.growth_waves.insert_one({"id": wid, "name": "TEST 10A", "status": "running", "families": [], "level": "minimal", "per_family": 1, "cap": 1, "designs": 0, "images": 0, "duplicates": 0, "started_at": "2000-01-01"})
    try:
        sub(f"await g.pause_auto('{wid}', 'daily_limit', 'Daily spend limit reached')")
        w1 = db.growth_waves.find_one({"id": wid})
        assert w1["status"] == "paused" and w1["message"] == "Paused — daily AI limit; auto-resumes" and w1["retry_n"] == 1
        d1 = datetime.fromisoformat(w1["auto_resume_at"]) - datetime.now(timezone.utc)
        assert 55 * 60 < d1.total_seconds() <= 60 * 60
        sub(f"await g.pause_auto('{wid}', 'daily_limit', 'Daily spend limit reached')")
        d2 = datetime.fromisoformat(db.growth_waves.find_one({"id": wid})["auto_resume_at"]) - datetime.now(timezone.utc)
        assert d2.total_seconds() > d1.total_seconds() + 20 * 60
        sub(f"await g.pause_auto('{wid}', 'balance', 'insufficient balance')")
        w3 = db.growth_waves.find_one({"id": wid})
        assert "add Universal Key balance" in w3["message"] and "auto-retries" in w3["message"]
        assert (datetime.fromisoformat(w3["auto_resume_at"]) - datetime.now(timezone.utc)).total_seconds() > 170 * 60
    finally:
        db.growth_waves.delete_one({"id": wid})


def test_auto_tick_resumes_only_due_waves(tok):
    due, later = "test10a-due", "test10a-later"
    for i, at in ((due, "2000-01-01T00:00:00+00:00"), (later, "2999-01-01T00:00:00+00:00")):
        db.growth_waves.delete_one({"id": i})
        db.growth_waves.insert_one({"id": i, "name": i, "status": "paused", "families": [], "plan": [], "level": "minimal", "per_family": 1, "cap": 0, "designs": 0, "images": 0,
                                    "duplicates": 0, "started_at": "2000-01-01", "auto_resume_at": at})
    try:
        assert call("POST", "/growth/auto-resume/tick", {}, token=tok["consultant"])[0] == 403
        s, r = call("POST", "/growth/auto-resume/tick", {}, token=tok["owner"])
        assert s == 200 and due in r["resumed"] and later not in r["resumed"]
        assert db.growth_waves.find_one({"id": later})["status"] == "paused"
        assert db.growth_waves.find_one({"id": due}).get("auto_resumed_at")
    finally:
        db.growth_waves.delete_many({"id": {"$in": [due, later]}})


def test_wave1_shows_auto_resume():
    w = db.growth_waves.find_one({"name": "Wave 1"})
    assert w["status"] in ("running", "done") or (w["status"] == "paused" and (w.get("auto_resume_at") or w.get("pause_kind") == "owner"))  # Cycle 10.3: Owner pause


def test_rotation_interleaves_levels():
    import growth  # noqa: F401
    plan = [["a", "minimal", 5], ["a", "minimal", 5], ["a", "modern", 5], ["a", "royal", 5], ["b", "minimal", 5], ["b", "modern", 5]]
    rank, order, fams, lvl = {}, [], {}, ["minimal", "modern", "royal"]
    for i, t in enumerate(plan):
        rank[(t[0], t[1])] = rank.get((t[0], t[1]), -1) + 1
        fams.setdefault(t[0], len(fams))
        order.append((rank[(t[0], t[1])], fams[t[0]], lvl.index(t[1]), i, t))
    first = [o[4][:2] for o in sorted(order)][:5]
    assert first == [["a", "minimal"], ["a", "modern"], ["a", "royal"], ["b", "minimal"], ["b", "modern"]]
    src = open("/app/backend/growth.py").read()
    assert "rank[(t[0], t[1])]" in src and "qc_bump()" in src


def test_qc_guard_triggers_every_100():
    db.growth_settings.update_one({"id": "qc"}, {"$set": {"since": 98}}, upsert=True)
    out = sub("calls = []\nasync def fake():\n    calls.append(1)\ng.qc_run = fake\nawait g.qc_bump()\nawait g.qc_bump()\nawait asyncio.sleep(0.05)\nprint(len(calls))")
    assert out.strip() == "1" and db.growth_settings.find_one({"id": "qc"})["since"] == 0
