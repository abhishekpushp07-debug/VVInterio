# CAT1 acceptance (C1.1+): the live tag list — read-only checks plus tscheck- tags the test creates and archives
import httpx

from conftest import BASE, client_for
from fm2_helpers import DB


def test_c11_groups_seed_and_rights():
    assert httpx.get(f"{BASE}/tags").status_code == 401
    o, d = client_for("owner@vvinterio.test"), client_for("designer@vvinterio.test")
    g = o.get("/tags").json()["groups"]
    assert [x["id"] for x in g] == ["categories", "rooms", "styles", "materials", "colours"]
    cats = {t["name"]: t for t in g[0]["tags"]}
    rooms = {t["id"]: t for t in g[1]["tags"]}
    for n in ("Bed", "Wardrobe", "False ceiling", "TV unit", "Kitchen", "Study", "Pooja", "Dining", "Sofa", "Crockery", "Shoe rack", "Dresser", "Lighting", "Wall panel", "Flooring", "Curtains", "Decor"):
        assert n in cats and cats[n]["rooms"] and set(cats[n]["rooms"]) <= set(rooms), n
    assert {t["name"] for t in rooms.values() if t["fit_room"]} >= {"Living", "Master bedroom", "Kitchen", "Dining", "Bath", "Kids room"}
    assert all(t["id"].startswith("tg-") for x in g for t in x["tags"]) and len(g[2]["tags"]) >= 40 and len(g[3]["tags"]) >= 18 and len(g[4]["tags"]) >= 60
    assert d.get("/tags?group=rooms").json()["groups"][0]["id"] == "rooms"  # the Designer reads
    e = o.get("/tags/export").json()
    assert "Bed" in e["categories_by_room"]["Master bedroom"] and e["optionTypes"] and e["seed"].endswith("vv_option_types.json")
    assert DB.tags.count_documents({}) == len({t["id"] for t in DB.tags.find({}, {"id": 1})})  # stable ids, no duplicates after re-seeds
