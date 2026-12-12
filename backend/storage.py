import os
import time

import requests

STORAGE_BASE = (os.environ.get("INTEGRATION_PROXY_URL") or "").strip() or "https://integrations.emergentagent.com"
STORAGE_URL = STORAGE_BASE.rstrip("/") + "/objstore/api/v1/storage"
APP_NAME = "vv-interio"

_session = requests.Session()
_session.mount("https://", requests.adapters.HTTPAdapter(pool_connections=8, pool_maxsize=48))


def storage_key() -> str:
    key = os.environ.get("EMERGENT_STORAGE_KEY")
    if not key:
        raise RuntimeError("EMERGENT_STORAGE_KEY is not set")
    return key


def put_object(path: str, data: bytes, content_type: str) -> dict:
    last = None
    for attempt in range(4):
        try:
            resp = _session.put(f"{STORAGE_URL}/objects/{path}",
                                headers={"X-Storage-Key": storage_key(), "Content-Type": content_type},
                                data=data, timeout=120)
            if resp.status_code in (502, 503, 504):
                last = RuntimeError(f"storage {resp.status_code}")
                time.sleep(1.5 * (attempt + 1))
                continue
            resp.raise_for_status()
            return resp.json()
        except requests.ConnectionError as e:
            last = e
            time.sleep(1.5 * (attempt + 1))
    raise last


def get_object(path: str) -> tuple[bytes, str]:
    resp = _session.get(f"{STORAGE_URL}/objects/{path}", headers={"X-Storage-Key": storage_key()}, timeout=60)
    resp.raise_for_status()
    return resp.content, resp.headers.get("Content-Type", "application/octet-stream")
