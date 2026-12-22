"""REL1 JRN-1498: 528-flat load — p75 <= 800 ms over 50 calls; Coverage has 6 towers. Read-only (copy preview does not write)."""
import json
import time

import httpx
import pytest

from conftest import client_for

FX = {}  # REL3: made fresh for this module (was a stale /app/.vv_local/rel1/fx.json pointing at a dropped fixture)


@pytest.fixture(scope="module", autouse=True)
def _fx():
    import uitest_rel1_fixture as rf
    rf.drop(rf.NAME)
    FX.update(rf.make())
    yield
    rf.drop(rf.NAME)
API = "http://localhost:8001/api"


def _p75(f, n=50):
    ms, r = [], None
    for _ in range(n):
        t0 = time.perf_counter()
        r = f()
        ms.append((time.perf_counter() - t0) * 1000)
    ms.sort()
    return r, ms[int(n * 0.75)]


def test_load_p75_528_flats():
    o = client_for("owner@vvinterio.test")
    sid, liv = FX["session"], FX["spaces_marine"]["Living room"]
    calls = {
        "pack": lambda: o.get(f"/vv/flats/{FX['unit']}/pack"),
        "inspo": lambda: o.get(f"/card1/{sid}/inspo", params={"space": liv}),
        "hub": lambda: o.get(f"/card1/{sid}/hub"),
        "copy_preview": lambda: o.post("/vv/copy/preview", json=FX["copy_body"]),
    }
    res = {}
    for k, f in calls.items():
        r, p = _p75(f)
        assert r.status_code == 200, (k, r.status_code, r.text[:200])
        res[k] = round(p)
    print("p75", res)
    assert all(v <= 800 for v in res.values()), res


def test_coverage_six_towers():
    o = client_for("owner@vvinterio.test")
    r = o.get("/vv/coverage", params={"include_tests": True})
    rows = [x for x in r.json()["rows"] if FX["project"] in json.dumps(x) or "REL1" in str(x.get("project"))]
    print(len(rows), {x.get("tower") for x in rows})
    txt = json.dumps(rows)
    assert r.status_code == 200, r.text[:200]
    for t in ["Aqua", "Marine", "Olive", "Pearl", "Aries", "Orion"]:
        assert t in txt, t


def test_tv_state_fast():
    r, p = _p75(lambda: httpx.get(f"{API}/public/tv/state", params={"token": FX["tv"]}), n=20)
    assert r.status_code == 200 and p <= 2000, (r.status_code, p)
