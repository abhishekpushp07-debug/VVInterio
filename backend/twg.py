"""TEST WRITE GUARD: in a local test request, writes to families / selections / versions must target the test's own registered fixtures."""
import contextvars
from fastapi import HTTPException

ON = contextvars.ContextVar("twg_on", default=False)
GUARDED = {"projects": "id", "card1_selections": "family_id", "card1_undo": "family_id", "pre5_versions": "family_id", "present_sessions": "family_id", "drm1_uploads": "family_id"}
WRITES = ("update_one", "update_many", "delete_one", "delete_many", "replace_one", "find_one_and_update", "find_one_and_delete", "find_one_and_replace")


class Blocked(HTTPException):
    def __init__(self, coll, ids):
        super().__init__(409, f"TEST WRITE GUARD: {coll} write on non-fixture record(s) {sorted(ids)[:5]}")


class _Coll:
    def __init__(self, real, name, reg):
        self._real, self._name, self._reg = real, name, reg

    def __getattr__(self, attr):
        fn = getattr(self._real, attr)
        if not ON.get() or attr not in WRITES + ("insert_one",):
            return fn
        if attr == "insert_one":
            async def ins(doc, *a, **kw):
                r = await fn(doc, *a, **kw)
                if self._name == "projects" and doc.get("id"):
                    await self._reg.update_one({"id": doc["id"]}, {"$set": {"id": doc["id"], "by": "auto"}}, upsert=True)
                return r
            return ins

        async def guarded(flt, *a, **kw):
            key = GUARDED[self._name]
            ids = {d.get(key) async for d in self._real.find(flt, {"_id": 0, key: 1}).limit(200)} - {None}
            if ids:
                ok = set(await self._reg.distinct("id", {"id": {"$in": list(ids)}}))
                if ids - ok:
                    raise Blocked(self._name, ids - ok)
            return await fn(flt, *a, **kw)
        return guarded


STAMPED = {"boards"}  # VB1 / DRM1: every write bumps a DB stamp, so every process's board / merge cache rebuilds at once (not on a timer)


class _Stamped:
    def __init__(self, real, name, root):
        self._real, self._name, self._root = real, name, root

    def __getattr__(self, attr):
        fn = getattr(self._real, attr)
        if attr not in WRITES + ("insert_one", "insert_many", "bulk_write"):
            return fn

        async def write(*a, **kw):
            r = await fn(*a, **kw)
            await self._root.settings.update_one({"id": f"{self._name}_stamp"}, {"$inc": {"n": 1}}, upsert=True)
            return r
        return write


class GuardedDB:
    def __init__(self, real):
        self._real = real

    def __getattr__(self, name):
        col = getattr(self._real, name)
        if name in STAMPED:
            return _Stamped(col, name, self._real)
        return _Coll(col, name, self._real.test_registry) if name in GUARDED else col

    def __getitem__(self, name):
        return self.__getattr__(name)
