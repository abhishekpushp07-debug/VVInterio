import random
from conftest import BASE

GM_C1102 = "5c8e99951de3"


def mob():
    return "9" + "".join(random.SystemRandom().choice("0123456789") for _ in range(9))


def ver(c, fid):
    return c.get(f"/families/{fid}/indesign").json()["version"]


def op(c, fid, **b):
    b.setdefault("version", ver(c, fid))
    return c.patch(f"/families/{fid}/selection", json=b)


def p7_family(c, name, swaps=2, extra=True):
    r = c.post("/families", json={"name": name, "mobile": mob(), "unit_id": GM_C1102, "brief": "Warm wood, calm linen"})
    assert r.status_code == 200, r.text
    f = r.json()
    fid, rooms = f["id"], f["flats"][0]["rooms"]
    liv = next(x for x in rooms if x["area_type"] == "living")
    bal = next(x for x in rooms if x["area_type"] == "balcony")
    assert c.patch(f"/families/{fid}/rooms", json={"unit_id": GM_C1102, "room_id": liv["room_id"], "retained": "Sofa"}).status_code == 200
    assert c.patch(f"/families/{fid}/rooms", json={"unit_id": GM_C1102, "room_id": bal["room_id"], "scope": "deferred"}).status_code == 200
    assert op(c, fid, op="choose", style_id="minimal-1").status_code == 200
    cz = c.get(f"/families/{fid}/customise").json()
    done = 0
    for rm in cz["rooms"]:
        for line in rm["lines"]:
            if done >= swaps or line["retained"]:
                continue
            al = c.get(f"/families/{fid}/customise/alternatives", params={"room_id": rm["room_id"], "slot_id": line["slot_id"]}).json()
            alt = next((i for i in al["items"] if i["key"] != line["item"]["key"]), None)
            if alt and op(c, fid, op="swap", room_id=rm["room_id"], slot_id=line["slot_id"], item_key=alt["key"]).status_code == 200:
                done += 1
    if extra:
        rm = cz["rooms"][0]
        assert op(c, fid, op="extra_add", room_id=rm["room_id"], item_key=rm["lines"][0]["item"]["key"]).status_code == 200
    return {"id": fid, "living": liv["room_id"], "balcony": bal["room_id"], "rooms": rooms}
