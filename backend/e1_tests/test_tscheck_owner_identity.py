"""Owner identity step on a throwaway DB with a fake password: rename in production, add in preview, idempotent, marker respected, skip when unset."""
import asyncio
import logging
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from motor.motor_asyncio import AsyncIOMotorClient  # noqa: E402

import seed  # noqa: E402
from core import hash_pw, verify_pw  # noqa: E402

FAKE = "fake-" + uuid.uuid4().hex[:4]


def run(test):
    async def go():
        cl = AsyncIOMotorClient(os.environ["MONGO_URL"])
        d = cl[f"t_owner_{uuid.uuid4().hex[:6]}"]
        await d.users.create_index("email", unique=True)
        await d.users.insert_one({"id": "seed-owner", "name": "Meera Kapoor", "first_name": "Meera", "email": seed.SEED_OWNER_EMAIL, "role": "Owner", "test_only": True, "password_hash": hash_pw("x" * 12)})
        try:
            await test(d)
        finally:
            await cl.drop_database(d.name)
    asyncio.run(go())


def test_production_renames_in_place_and_is_idempotent():
    async def t(d):
        assert await seed.owner_identity(d, {"OWNER_LOGIN_PASSWORD": FAKE}) == "renamed"
        u = await d.users.find_one({"id": "seed-owner"})
        assert u["email"] == seed.OWNER_EMAIL and u["name"] == u["first_name"] == "Manishankar" and u["test_only"] is False and verify_pw(FAKE, u["password_hash"])
        assert not await d.users.find_one({"email": seed.SEED_OWNER_EMAIL})  # the old login stops working
        await d.users.update_one({"id": "seed-owner"}, {"$set": {"password_hash": hash_pw("changed-in-app")}})
        assert await seed.owner_identity(d, {"OWNER_LOGIN_PASSWORD": FAKE}) == "done"  # marker: a later password change is never overwritten
        assert verify_pw("changed-in-app", (await d.users.find_one({"id": "seed-owner"}))["password_hash"]) and await d.users.count_documents({}) == 1
    run(t)


def test_preview_adds_an_extra_owner():
    async def t(d):
        await d.users.insert_one({"id": "seed-designer", "name": "Kavya Iyer", "email": "designer@vvinterio.test", "role": "Designer", "test_only": True})  # preview has the test roles
        assert await seed.owner_identity(d, {"OWNER_LOGIN_PASSWORD": FAKE}) == "added"
        await d.migrations.delete_many({})
        await d.users.delete_one({"email": seed.OWNER_EMAIL})
        assert await seed.owner_identity(d, {"OWNER_LOGIN_PASSWORD": FAKE, "VV_SEED_TEST_ACCOUNTS": "1"}) == "added"
        assert await d.users.find_one({"email": seed.SEED_OWNER_EMAIL}) and (await d.users.find_one({"email": seed.OWNER_EMAIL}))["role"] == "Owner"
        assert await seed.owner_identity(d, {"OWNER_LOGIN_PASSWORD": FAKE, "VV_SEED_TEST_ACCOUNTS": "1"}) == "done" and await d.users.count_documents({}) == 3
    run(t)


def test_skip_with_warning_when_unset(caplog):
    async def t(d):
        with caplog.at_level(logging.WARNING):
            assert await seed.owner_identity(d, {}) == "skipped"
        assert "OWNER_LOGIN_PASSWORD is not set" in caplog.text and not await d.migrations.find_one({})
    run(t)


def test_production_restart_never_recreates_the_seed_owner(monkeypatch):
    import fresh1
    async def t(d):
        monkeypatch.setattr(seed, "db", d)
        monkeypatch.setattr(fresh1, "db", d)
        monkeypatch.setenv("SEED_STAFF_PASSWORD", FAKE + "-staff")
        monkeypatch.setenv("OWNER_LOGIN_PASSWORD", FAKE)
        monkeypatch.delenv("VV_SEED_TEST_ACCOUNTS", raising=False)
        for _ in range(2):  # first boot renames, second boot must not bring owner@vvinterio.test back
            await seed.seed()
        assert not await d.users.find_one({"email": seed.SEED_OWNER_EMAIL})
        owners = [u async for u in d.users.find({"role": "Owner"}, {"_id": 0, "id": 1, "email": 1})]
        assert owners == [{"id": "seed-owner", "email": seed.OWNER_EMAIL}]
    run(t)
