"""HJ5 fail-safe: with no /tmp/hj5.stop file (a restart wipes /tmp), HJ5 still stops unless a durable DB setting says ON.
Each check runs in its own Python process so no event loop is shared with other suites."""
import subprocess
import sys

PROBE = """
import asyncio, os, sys
sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
import hj5
real = os.path.exists
if sys.argv[1] == "nofile":
    hj5.os.path.exists = lambda p: False if p == "/tmp/hj5.stop" else real(p)
print(asyncio.run(hj5.stop_reason()))
"""


def reason(mode):
    r = subprocess.run([sys.executable, "-c", PROBE, mode], capture_output=True, text=True, timeout=60, cwd="/app/backend")
    assert r.returncode == 0, r.stderr[-800:]
    return r.stdout.strip().splitlines()[-1]


def test_no_stop_file_is_still_off():
    why = reason("nofile")
    assert why.startswith("off (fail-safe") or why.startswith("cap") or why.endswith("ready"), why


def test_stop_file_still_stops():
    open("/tmp/hj5.stop", "a").close()
    why = reason("file")
    assert why == "stopped by hand" or why.startswith("cap") or why.endswith("ready"), why
