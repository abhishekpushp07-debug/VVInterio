import uuid

from pdf1_helpers import photo
from spec1_helpers import cat, society, up


def world(o, wardrobe=3, ceiling=1):
    """tscheck society (T1: 101, 201) + a family on T1-101 + a Present session; tower: `wardrobe` Wardrobe pictures, project: `ceiling` False ceiling picture."""
    sfx = uuid.uuid4().hex[:6]
    S = society(o, f"insp2-{sfx}", towers="T1", flats=("101", "201"))
    fid = S["flats"]["T1"]["101"]
    w, c = cat(o, "Wardrobe")["id"], cat(o, "False ceiling")["id"]
    S["tower_items"] = [x["id"] for x in up(o, "tower", S["towers"]["T1"], w, [(f"w{i}.jpg", photo(int(sfx, 16) + i, 1600, 1000), "image/jpeg") for i in range(wardrobe)],
                                             caption="tscheck walnut wardrobe")["items"]] if wardrobe else []
    S["project_items"] = [x["id"] for x in up(o, "project", S["sid"], c, [(f"c{i}.jpg", photo(int(sfx, 16) + 50 + i, 1600, 1000), "image/jpeg") for i in range(ceiling)])["items"]] if ceiling else []
    r = o.post("/families", json={"name": f"tscheck-insp2-{sfx} family", "mobile": "97" + str(int(sfx, 16) % 10 ** 8).zfill(8), "unit_id": fid})
    assert r.status_code == 200, r.text
    S["fam"] = r.json()["id"]
    S["unit"] = fid
    S["session"] = o.post(f"/families/{S['fam']}/present", json={}).json()["id"]
    return S
