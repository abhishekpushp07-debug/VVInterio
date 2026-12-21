"""VBL1 round trip on a throwaway "live" DB that has the Inspirational boards and palettes but NO Home Vibe or Design boards: dry run counts →
IMPORT → the quality gate re-checks the new pictures (real reads, free) → the Vibe Board shows exactly preview's Home Vibe + Design looks (parity
100%) → 0 pre-existing records changed → a second dry run adds 0 → Undo removes exactly what was added → a broken pointer leaves live unchanged.
The real preview DB is only read. 0 paid calls."""
import asyncio
import gzip
import hashlib
import json
import os
import sys

from motor.motor_asyncio import AsyncIOMotorClient

sys.path.insert(0, "/app/backend")
import core  # noqa: E402
import vb1  # noqa: E402
import vb2  # noqa: E402
import vibe_bundle  # noqa: E402

LIVE = "vvtest_vbl1_live"
REPORT = "/app/memory/product/vbl1/roundtrip.txt"
lines = []


def say(*a):
    lines.append(" ".join(str(x) for x in a))
    open(REPORT, "w").write("\n".join(lines) + "\n")


def _sig(doc):
    return hashlib.sha256(json.dumps(doc, sort_keys=True, default=str).encode()).hexdigest()


async def _all(d):
    out = {}
    for c in await d.list_collection_names():
        async for x in d[c].find({}):
            out[(c, str(x["_id"]))] = _sig({k: v for k, v in x.items() if k != "_id"})
    return out


def _point(src, target):
    """Every loaded backend module that reads the shared `db` now reads `target` (in this test process only)."""
    for m in list(sys.modules.values()):
        if getattr(m, "db", None) is src and str(getattr(m, "__file__", "")).startswith("/app/backend"):
            m.db = target


def test_vibe_bundle_roundtrip_parity():
    async def go():
        cli = AsyncIOMotorClient(os.environ["MONGO_URL"])
        real = core.db
        prev = await vb1.merged(force=True)
        prev_vb2 = {r["code"]: r.get("asset_id") for r in prev if r["source"] in ("homevibe", "design")}
        prev_other = sorted(r["code"] for r in prev if not r["source"] in ("homevibe", "design"))
        m = json.loads(gzip.decompress(gzip.compress(json.dumps(await vibe_bundle.export_ref(real), default=str).encode())))
        await cli.drop_database(LIVE)
        live = cli[LIVE]
        try:
            # live as it is today: the boards prod_pack carried (everything but Designs) with their posters and pictures; no vibe_boards
            boards = [b async for b in real.boards.find({"type": {"$ne": "design"}}, {"_id": 0})]
            await live.boards.insert_many(boards)
            pr = [p async for p in real.poster_renders.find({"board_id": {"$in": [b["id"] for b in boards]}}, {"_id": 0})]
            await live.poster_renders.insert_many(pr)
            aids = {p["asset_id"] for p in pr} | {i["asset_id"] for b in boards for i in b.get("images") or [] if isinstance(i, dict) and i.get("asset_id")}
            await live.assets.insert_many([a async for a in real.assets.find({"id": {"$in": list(aids)}}, {"_id": 0})])
            for c in ("settings", "app_settings", "tag_usage"):
                docs = [x async for x in real[c].find({}, {"_id": 0})]
                if docs:
                    await live[c].insert_many(docs)
            await live.settings.delete_many({"id": "jobs_pause"})
            _point(real, live)
            before_rows = await vb1.merged(force=True)
            assert not any(r["source"] in ("homevibe", "design") for r in before_rows)
            before = await _all(live)

            dry = await vibe_bundle.import_ref(live, m, dry_run=True)
            say("dry run", json.dumps(dry["counts"]))
            assert dry["counts"]["homevibe"]["to_add"] == len(m["vibe_boards"]) == 423 and dry["counts"]["designs"]["to_add"] == len(m["designs"]) == 57
            assert dry["counts"]["homevibe"]["to_skip"] == 0 and dry["counts"]["designs"]["to_skip"] == 0 and await live.vibe_boards.count_documents({}) == 0
            done = await vibe_bundle.import_ref(live, m, dry_run=False)
            covers = (await live.vibe_bundle_imports.find_one({"id": done["batch"]}))["covers"]
            g = await vb2.gate_refresh(ids=covers, max_age_h=0)
            say("gate re-check on the new pictures", g)
            after_rows = await vb1.merged(force=True)
            live_vb2 = {r["code"]: r.get("asset_id") for r in after_rows if r["source"] in ("homevibe", "design")}
            par = len(set(live_vb2) & set(prev_vb2)) / len(prev_vb2)
            say(f"parity {par:.1%} · preview {len(prev_vb2)} Home Vibe + Design looks · live {len(live_vb2)} · total preview {len(prev)} live {len(after_rows)}")
            assert live_vb2 == prev_vb2 and sorted(r["code"] for r in after_rows if not r["source"] in ("homevibe", "design")) == prev_other and len(after_rows) == len(prev)
            after = await _all(live)
            changed = [k for k, v in before.items() if after.get(k) != v and k[0] != "settings"]
            say("pre-existing records changed:", len(changed))
            assert not changed
            again = await vibe_bundle.import_ref(live, m, dry_run=True)
            assert again["to_add"] == 0
            await vibe_bundle.revert_ref(live, done["batch"])
            back = await vb1.merged(force=True)
            assert not any(r["source"] in ("homevibe", "design") for r in back) and len(back) == len(before_rows)
            assert {k: v for k, v in (await _all(live)).items() if k[0] not in ("settings", "vibe_bundle_imports", "vb2_gate")} == \
                {k: v for k, v in before.items() if k[0] != "settings"}
        finally:
            _point(live, real)
            await cli.drop_database(LIVE)
    asyncio.run(go())


def test_broken_pointer_and_unreachable_pictures_change_nothing():
    import lib1_live
    from core import AppError

    async def go():
        n = await core.db.vibe_bundle_imports.count_documents({})
        was = lib1_live.VIBE_POINTER
        lib1_live.VIBE_POINTER = "preview/bundles/vibe-missing-fixture.json"  # JRN-1884: a broken pointer (this process only)
        try:
            try:
                await lib1_live._vibe_stored()
                raise AssertionError("expected an error")
            except AppError as e:
                assert e.status == 502 and e.message == "Couldn't read the vibe boards bundle"
        finally:
            lib1_live.VIBE_POINTER = was
        bad = {"assets": [{"id": "vbl1-x", "width": 1600, "height": 900, "variants": {"card": {"path": "vv-interio/catalogue/vbl1-missing/card.webp"}}}]}
        try:
            await lib1_live._vibe_reachable(bad)
            raise AssertionError("expected an error")
        except AppError as e:
            assert e.status == 502 and "nothing was imported" in e.message
        assert await core.db.vibe_bundle_imports.count_documents({}) == n
    asyncio.run(go())
