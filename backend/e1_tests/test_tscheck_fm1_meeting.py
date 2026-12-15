from fm1_helpers import C1102, OWNER_FAM, OWNER_LAYOUT, OWNER_TOUR, P101, SITE  # noqa: F401


def test_p101_owner_tour_13_rooms(owner):
    y = owner.get(f"/families/{OWNER_FAM}/your-flat", params={"unit_id": P101}).json()
    t = next(x["tour"] for x in y["tours"] if x["tour"]["id"] == OWNER_TOUR)
    names = [r["name"] for r in t["rooms"]]
    assert len(names) == 13 and names[0] == "Living" and names[-1] == "Bath 3"
    assert t["rooms"][names.index("Kitchen")]["src"].endswith("?room=6")

def test_flat_without_tour_empty(owner):
    y = owner.get(f"/families/{OWNER_FAM}/your-flat", params={"unit_id": C1102}).json()
    assert not y.get("tours")
