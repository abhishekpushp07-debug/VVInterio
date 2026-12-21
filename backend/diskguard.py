"""Disk guard: HJ2 collect, LIB1 runs and big test runs pause (and log why) when the shared /data/db disk has < 1.5 GB free, and
resume above 2 GB. The paused state is a flag file so every process agrees."""
import asyncio
import os
import shutil
import time

LOW, HIGH = 1.5 * 1024 ** 3, 2.0 * 1024 ** 3
FLAG, LOG = "/opt/vv_disk_paused", "/var/log/vv_diskguard.log"
PATH = "/data/db" if os.path.exists("/data/db") else "/"


def free() -> int:
    return shutil.disk_usage(PATH).free


def paused(who: str = "") -> bool:
    if not os.path.exists("/data/db"):  # deploy: production uses a managed Mongo (no local /data/db) — the guard is preview-only and never blocks there
        return False
    f = free()
    if os.path.exists(FLAG):
        if f > HIGH:
            os.remove(FLAG)
            _log(f"resumed ({f / 1024 ** 3:.2f} GB free) {who}")
            return False
        return True
    if f < LOW:
        open(FLAG, "w").write(str(time.time()))
        _log(f"PAUSED: only {f / 1024 ** 3:.2f} GB free on {PATH} (< 1.5 GB) {who}")
        return True
    return False


def _log(msg):
    try:
        with open(LOG, "a") as fh:
            fh.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}\n")
    except OSError:
        pass


async def wait(who: str):
    while paused(who):
        await asyncio.sleep(60)


def wait_sync(who: str):
    while paused(who):
        time.sleep(60)
