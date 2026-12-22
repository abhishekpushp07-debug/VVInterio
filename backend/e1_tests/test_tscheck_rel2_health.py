"""REL2 health pockets: CAT1 never leaves readers an empty set; MAS1 drop_orphans; fit cards projection keeps fills identical."""
import os
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402


def fresh_loop(mod, fn, *a):
    """REL3: a new loop with its own Motor client — another module's asyncio.run may have closed the loop core.db is bound to."""
    import asyncio
    from motor.motor_asyncio import AsyncIOMotorClient

    async def go():
        old, mod.db = mod.db, AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
        try:
            return await fn(*a)
        finally:
            mod.db = old
    return asyncio.new_event_loop().run_until_complete(go())


def test_cat1_rebuild_never_empty_and_idempotent():
    o = client_for("owner@vvinterio.test")
    first = o.get("/tags/unmapped").json()
    seen, stop = [], threading.Event()

    def read():
        while not stop.is_set():
            seen.append(db.tag_unmapped.count_documents({}) + db.tag_ignored.count_documents({}))
    t = threading.Thread(target=read)
    t.start()
    try:
        assert o.post("/tags/migrate", timeout=240).status_code == 200
    finally:
        stop.set()
        t.join()
    before = len(first) + db.tag_ignored.count_documents({})
    assert before == 0 or min(seen) > 0, "a reader saw an empty set during the rebuild"
    assert o.post("/tags/migrate", timeout=240).status_code == 200
    assert o.get("/tags/unmapped").json() == first  # same rows after a second rebuild


def test_drop_orphans_after_purge():
    import mas1
    lid = "rel2-orphan-layout"
    db.packages.delete_many({"layout_id": lid}); db.package_revs.delete_many({"package_id": "rel2-orphan-pkg"}); db.fit_rooms.delete_many({"layout_id": lid})  # noqa: E702  REL3: an interrupted run's rows
    db.packages.insert_one({"id": "rel2-orphan-pkg", "layout_id": lid})
    db.package_revs.insert_one({"package_id": "rel2-orphan-pkg", "rev": 1})  # an older revision without layout_id
    db.fit_rooms.insert_one({"id": "rel2-orphan-room", "layout_id": lid})
    try:
        n = fresh_loop(mas1, mas1.drop_orphans, lid)
    finally:  # never leave the orphan room behind (startup fit.build_all would warn on it)
        db.fit_rooms.delete_one({"id": "rel2-orphan-room"})
    assert n == 3 and not db.packages.find_one({"layout_id": lid}) and not db.package_revs.find_one({"package_id": "rel2-orphan-pkg"}) and not db.fit_rooms.find_one({"layout_id": lid})
