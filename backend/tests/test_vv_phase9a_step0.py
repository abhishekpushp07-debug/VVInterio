import time

import sys
sys.path.insert(0, "/app/backend")
import pytest
from smoke_api import call, login
from p7_fixture import db, fixture, op

SFX = str(int(time.time()) % 100000).zfill(5)


@pytest.fixture(scope="module")
def C():
    return login("consultant@vvinterio.test")


def code(name):
    return db.boards.find_one({"type": "editorial", "name": name}, {"_id": 0, "code": 1})["code"]


def test_step0a_room_type_image_match():
    from selpdf_8c import matching_image, room_type
    b = db.boards.find_one({"code": code("Wabi-Sabi")}, {"_id": 0})
    e = {"doc": b, "img": {i["slot"]: (f"ed_{i['slot']}.jpg", 1000) for i in b["images"]}}
    slot = next(i["slot"] for i in b["images"] if i["kind"] == "room" and "bedroom" in i["caption"].lower())
    assert room_type("Bedroom 2") == "bedroom" and matching_image(e, "Bedroom 2")[0] == f"ed_{slot}.jpg"
    assert matching_image(e, "Garage") is None and room_type("Pooja") == "puja"


def test_step0b_whole_flat_is_inherited_room_is_custom(C):
    f = fixture(C, "TEST P9 Inherit", "91" + SFX + "841", swaps=0, extra=False)
    try:
        fb = call("GET", f"/families/{f['id']}/moodboards", token=C)[1]
        r0 = fb["rooms"][0]["room_id"]
        op(C, f["id"], {"op": "board_room", "room_id": r0, "value": code("Japandi")})
        op(C, f["id"], {"op": "board_flat", "value": code("Wabi-Sabi")})
        fb = call("GET", f"/families/{f['id']}/moodboards", token=C)[1]
        assert fb["flat_board"] == code("Wabi-Sabi") and all(r["state"] == "Inherited" and r["board"]["code"] == code("Wabi-Sabi") and r["inherits"] == "flat" for r in fb["rooms"])
        op(C, f["id"], {"op": "board_room", "room_id": r0, "value": code("Maroon & Gold Heritage")})
        fb = call("GET", f"/families/{f['id']}/moodboards", token=C)[1]
        m = {r["room_id"]: r for r in fb["rooms"]}
        assert m[r0]["state"] == "Custom" and sum(r["state"] == "Custom" for r in fb["rooms"]) == 1
        op(C, f["id"], {"op": "board_undo"})
        op(C, f["id"], {"op": "board_undo"})
        fb = call("GET", f"/families/{f['id']}/moodboards", token=C)[1]
        m = {r["room_id"]: r for r in fb["rooms"]}
        assert fb["flat_board"] is None and m[r0]["state"] == "Custom" and m[r0]["board"]["code"] == code("Japandi")
        c1 = call("POST", f"/families/{f['id']}/confirm", token=C)[1]
        assert c1["template_version"] == "v2"
    finally:
        db.projects.delete_one({"id": f["id"]})


def test_step0b_flat_board_is_not_the_no_board_fallback(C):
    import json
    f = fixture(C, "TEST P9 FlatTheme", "91" + SFX + "842", swaps=0, extra=False)
    try:
        op(C, f["id"], {"op": "board_flat", "value": code("Japandi")})
        call("POST", f"/families/{f['id']}/confirm", token=C)
        d = json.dumps(db.projects.find_one({"id": f["id"]}, {"_id": 0}), default=str)
        meta = json.loads(d.split('"template_meta": ')[1].split("}")[0] + "}")
        assert meta["fallback"] is False and meta["theme_board"] == "Japandi"
    finally:
        db.projects.delete_one({"id": f["id"]})
