"""BK1.11: a ready tscheck family for an independent BOOK1 tester. Run from backend/e1_tests: python book1_fixture.py
Hearts (exact UI payloads): 2 pool pictures in rooms, 1 pool picture with NO room, 1 live Specific, 1 archived Specific, 1 WoA board on Balcony (no design picture).
Prints family id, unit id and a live share token. `scripts/archive_tscheck.py --all` archives it like any tscheck data."""
import uuid

from conftest import client_for
from p7_helpers import p7_family
from spec1_helpers import cat, up
from test_tscheck_book1 import heart



def make():
    o = client_for("owner@vvinterio.test")
    f = p7_family(o, f"tscheck-book1 tester {uuid.uuid4().hex[:4]}")
    unit = o.get(f"/insp2/families/{f['id']}/hearts").json()["unit_id"]
    pics = [x for pg in range(12) for x in o.get(f"/pool/flats/{unit}", params={"per": 96, "page": pg, "view": "pictures"}).json()["items"]]
    roomed = [x for x in pics if x.get("room") == "Living"][:2]
    loose = next(x for x in pics if not x.get("room"))
    for x in roomed + [loose]:  # PoolTab.heartPick
        heart(o, f["id"], {"kind": "picture", "id": x["key"], "picture_id": x["id"] if x["key"].startswith("pic:") else None, "title": x["title"], "asset_id": x["asset_id"],
                           "img": None if x["asset_id"] else x["large"]})
    real = [x for x in pics if x.get("asset_id")]
    spec, spec_asset = {}, {}
    for n, name in enumerate(("Sofa", "Wardrobe")):  # INSP2 Specific hearts on SPEC1 items of this flat (room comes from the category)
        src = real[n]
        it = up(o, "flat", unit, cat(o, name)["id"], [(f"{name}.jpg", o.get(f"/media/{src['asset_id']}/large").content, "image/jpeg")], caption=f"tscheck book1 {name.lower()} idea")["items"][0]
        heart(o, f["id"], {"kind": "specific", "id": it["id"], "title": f"tscheck book1 {name.lower()} idea", "asset_id": it["asset_id"]})
        spec[name] = it["id"]
        spec_asset[name] = it["asset_id"]
    o.post(f"/spec/items/{spec['Wardrobe']}/archive")  # the archived hearted Specific: must NOT appear in the book
    boards = [x for pg in range(3) for x in o.get(f"/pool/flats/{unit}", params={"per": 96, "page": pg, "view": "boards"}).json()["items"]]
    b = next(x for x in boards if x.get("room") == "Balcony")  # WoA poster heart: id = board code
    heart(o, f["id"], {"kind": "poster", "id": b["code"], "title": b["title"], "asset_id": b["asset_id"], "source": "Poster Studio", "room": b.get("room")})
    tok = o.post(f"/families/{f['id']}/shares", json={}).json()["token"]
    return {"live_specific_asset": spec_asset["Sofa"], "archived_specific_asset": spec_asset["Wardrobe"], "loose_title": loose["title"], "balcony_title": b["title"], "family_id": f["id"], "unit_id": unit, "share_token": tok, "live_specific": spec["Sofa"], "archived_specific": spec["Wardrobe"], "loose_picture": loose["key"], "balcony_board": b["code"]}


if __name__ == "__main__":
    print(make())
