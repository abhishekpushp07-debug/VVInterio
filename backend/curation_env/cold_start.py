"""OPS1 Q-703: stop / start the backend N times and time /api/health 200 (no torch in the main env)."""
import subprocess
import sys
import time
import urllib.request


def health():
    try:
        return urllib.request.urlopen("http://localhost:8001/api/health", timeout=2).status == 200
    except Exception:  # noqa: BLE001
        return False


out = []
for i in range(int(sys.argv[1]) if len(sys.argv) > 1 else 3):
    subprocess.run(["sudo", "supervisorctl", "stop", "backend"], capture_output=True)
    t0 = time.time()
    subprocess.run(["sudo", "supervisorctl", "start", "backend"], capture_output=True)
    while not health() and time.time() - t0 < 60:
        time.sleep(0.1)
    out.append(round(time.time() - t0, 2))
    print(f"cold restart {i + 1}: health 200 after {out[-1]} s", flush=True)
    time.sleep(4)
print("max", max(out))
