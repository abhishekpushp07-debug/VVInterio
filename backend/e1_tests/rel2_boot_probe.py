"""REL2 deploy probe: cold start → first 200 from /api/health, then the worker's RSS while idle (no requests). Preview only."""
import subprocess
import sys
import time

import httpx


def worker_rss():
    out = subprocess.run(["ps", "-eo", "pid,rss,cmd"], capture_output=True, text=True).stdout.splitlines()
    rows = [l.split(None, 2) for l in out if "/root/.venv/bin/" in l and ("spawn_main" in l or "uvicorn server:app" in l)]
    return max((int(r[1]) for r in rows), default=0) // 1024


subprocess.run(["sudo", "supervisorctl", "stop", "backend"], capture_output=True)
t0 = time.time()
subprocess.Popen(["sudo", "supervisorctl", "start", "backend"], stdout=subprocess.DEVNULL)
first = None
while time.time() - t0 < 60:
    try:
        if httpx.get("http://localhost:8001/api/health", timeout=1).status_code == 200:
            first = time.time() - t0
            break
    except Exception:
        pass
    time.sleep(0.1)
print(f"first /api/health 200 after {first:.1f} s" if first else "NO 200 within 60 s", flush=True)
worst = 0.0
while time.time() - t0 < 15:  # /health keeps answering while the background start-up steps run
    t = time.time()
    ok = httpx.get("http://localhost:8001/api/health", timeout=10).status_code == 200
    worst = max(worst, time.time() - t)
    assert ok
    time.sleep(0.2)
print(f"/api/health during start-up steps: always 200, slowest {worst * 1000:.0f} ms", flush=True)
for at in [int(a) for a in (sys.argv[1:] or ["5", "30", "90", "180"])]:
    time.sleep(max(0, t0 + at - time.time()))
    print(f"t+{at}s worker RSS {worker_rss()} MB", flush=True)
