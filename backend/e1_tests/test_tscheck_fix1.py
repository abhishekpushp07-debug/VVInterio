# FIX1 (P18): GET /fit/layouts/{id} never answers 500 — right after a flat type is created, or when its fitted options are missing
import asyncio

import pytest

from conftest import client_for

MADE = []


@pytest.fixture(scope="module")
def owner():
    return client_for("owner@vvinterio.test")


@pytest.fixture(autouse=True)
def _drop(owner):
    yield
    while MADE:
        owner.post(f"/trash/delete/flat_type/{MADE.pop()}")


def test_new_layout_fetched_immediately_never_500(owner, suffix):
    r = owner.post("/flat-type-library", json={"code": f"TSCHK-FIX1-{suffix}", "name": f"tscheck-fix1-{suffix}", "bhk": "1 BHK", "carpet_sqft": 480,
                                               "rooms": [{"name": "Bed", "area_type": "bedroom", "L": 11.5, "W": 10.75}]})
    assert r.status_code == 200, r.text
    lid = r.json()["id"]
    MADE.append(lid)
    g = owner.get(f"/fit/layouts/{lid}")
    assert g.status_code in (200, 404), g.text
    if g.status_code == 404:
        assert g.json()["error"]["message"] == "Layout not ready yet"
    else:
        assert g.json()["flat_type"]["id"] == lid and isinstance(g.json()["rooms"], list)


def test_missing_fit_design_is_404_not_ready():
    from dotenv import load_dotenv
    load_dotenv("/app/backend/.env")
    import fit
    from core import AppError

    class Coll:  # no Motor I/O here: a real query would bind the shared client to this test's short-lived event loop
        async def find_one(self, *a, **k):
            return {"id": "tscheck-fix1", "name": "tscheck-fix1", "code": "TSCHK-FIX1"}

    class Db:
        layouts = Coll()

    async def none(_lid):
        return None

    async def go():
        real = fit.fit_of, fit.db
        fit.fit_of, fit.db = none, Db()
        try:
            with pytest.raises(AppError) as e:
                await fit.layout_page("tscheck-fix1", user={"role": "Owner"})
            return e.value
        finally:
            fit.fit_of, fit.db = real
    e = asyncio.run(go())
    assert e.status == 404 and e.message == "Layout not ready yet"


def test_unknown_layout_still_404(owner):
    r = owner.get("/fit/layouts/no-such-layout")
    assert r.status_code == 404 and r.json()["error"]["message"] == "No such flat type"
