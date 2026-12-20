import os
import time

import requests

STORAGE_BASE = (os.environ.get("INTEGRATION_PROXY_URL") or "").strip() or "https://integrations.emergentagent.com"
STORAGE_URL = STORAGE_BASE.rstrip("/") + "/objstore/api/v1/storage"
APP_NAME = "vv-interio"

_session = requests.Session()
_session.mount("https://", requests.adapters.HTTPAdapter(pool_connections=8, pool_maxsize=48))


_minted = {}


def storage_key(force: bool = False) -> str:
    """EMERGENT_STORAGE_KEY when set (preview); otherwise mint one per process from EMERGENT_LLM_KEY via /init (production)."""
    key = os.environ.get("EMERGENT_STORAGE_KEY")
    if key:
        return key
    if force or "key" not in _minted:
        llm = os.environ.get("EMERGENT_LLM_KEY")
        if not llm:
            raise RuntimeError("Neither EMERGENT_STORAGE_KEY nor EMERGENT_LLM_KEY is set — object storage unavailable")
        r = _session.post(f"{STORAGE_URL}/init", json={"emergent_key": llm}, timeout=30)
        r.raise_for_status()
        _minted["key"] = r.json()["storage_key"]
    return _minted["key"]


def put_object(path: str, data: bytes, content_type: str) -> dict:
    """STO3: every app write goes through the Supabase adapter (Emergent only as its recorded fallback). The caller's own path stays
    readable: get_object() finds the file by that path in store_files."""
    import supa1
    key = path.removeprefix(f"{APP_NAME}/")
    rec = supa1.put_bytes(key, data, content_type, key.split("/")[0], orig_path=path)
    return {"path": rec["path"], "size": len(data)}


def _emergent_put(path: str, data: bytes, content_type: str) -> dict:
    import supa1
    if supa1.TEST.get():  # STO3: tests and fixtures never write to Emergent
        return {"path": supa1._fake_put(path, data, content_type, "emergent"), "size": len(data)}
    supa1.count_write("emergent")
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
    if path.startswith("fake://"):  # STO3: test / fixture files
        import supa1
        return supa1.fake_read(path)
    if path.startswith("sb://"):  # SUPA1: files saved on Supabase Storage (path says where the file lives)
        import supa1
        return supa1.read(path)
    import supa1
    q = {"orig_path": path, "store": {"$in": ["supabase", "emergent"]}, **({} if supa1.TEST.get() else {"fake": {"$ne": True}})}  # real reads never see test files
    moved = supa1._sdb.store_files.find_one(q, {"_id": 0, "path": 1}, sort=[("created_at", -1)])
    if moved and moved["path"] != path:  # STO3: written via put_object under this path, stored on Supabase / the fake store
        try:
            return get_object(moved["path"])
        except RuntimeError:  # a swept test file → the caller's own (older, real) path
            pass
    try:
        resp = _session.get(f"{STORAGE_URL}/objects/{path}", headers={"X-Storage-Key": storage_key()}, timeout=60)
    except requests.exceptions.ConnectionError:  # QA1: the storage host sometimes drops a pooled connection — one retry
        resp = _session.get(f"{STORAGE_URL}/objects/{path}", headers={"X-Storage-Key": storage_key()}, timeout=60)
    if not resp.ok and not supa1.TEST.get():  # a background worker (pdf1) reading a file a test request wrote → the fake copy, only if no real file exists
        fake = supa1._sdb.store_files.find_one({"orig_path": path, "fake": True}, {"_id": 0, "path": 1}, sort=[("created_at", -1)])
        if fake:
            return supa1.fake_read(fake["path"])
    resp.raise_for_status()
    return resp.content, resp.headers.get("Content-Type", "application/octet-stream")
