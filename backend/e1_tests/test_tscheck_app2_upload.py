"""APP2 JRN-1110/1111/1112/1113/1114: site photo upload, tower inheritance, resize, retry integrity, roles."""
from app2_helpers import FLAT, TOWER, jpg, resolved, tag, upload
from conftest import client_for

ARCH = []


def _done(c):
    for i in ARCH:
        c.post(f"/spec/items/{i}/archive")
    ARCH.clear()


def test_flat_upload_three_wardrobe_master(owner):
    d = client_for("designer@vvinterio.test")
    w, mb = tag(d, "categories", "Wardrobe"), tag(d, "rooms", "Master bedroom")
    r = upload(d, "flat", FLAT, [(f"tscheck-app2-{i}.jpg", jpg(), "image/jpeg") for i in range(3)], category_id=w["id"], room_id=mb["id"], caption="tscheck-app2")
    assert r.status_code == 200, r.text
    ids = [x["id"] for x in r.json()["items"]]
    ARCH.extend(ids)
    assert len(ids) == 3
    got = resolved(d)
    for i in ids:
        assert got[i]["category"] == "Wardrobe" and got[i]["room"] == "Master bedroom", got[i]
    _done(owner)


def test_tower_upload_inherits(owner):
    w = tag(owner, "categories", "Wardrobe")
    r = upload(owner, "tower", TOWER, [("tscheck-app2-t.jpg", jpg(), "image/jpeg")], category_id=w["id"])
    assert r.status_code == 200, r.text
    i = r.json()["items"][0]["id"]
    ARCH.append(i)
    x = resolved(owner)[i]
    assert x["from"].startswith("From tower"), x
    _done(owner)


def test_retry_integrity_five_distinct(owner):
    """Mobile sends one file per request; simulate 2 sent + 3 retried -> exactly 5, no dupes; re-sending a sent one is merged."""
    w = tag(owner, "categories", "Wardrobe")
    files = [jpg() for _ in range(5)]
    ids = []
    for f in files[:2]:
        ids += [x["id"] for x in upload(owner, "flat", FLAT, [("a.jpg", f, "image/jpeg")], category_id=w["id"]).json()["items"]]
    for f in files[2:]:
        ids += [x["id"] for x in upload(owner, "flat", FLAT, [("b.jpg", f, "image/jpeg")], category_id=w["id"]).json()["items"]]
    ARCH.extend(ids)
    dup = [x["id"] for x in upload(owner, "flat", FLAT, [("a.jpg", files[0], "image/jpeg")], category_id=w["id"]).json()["items"]]
    ARCH.extend(dup)
    got = resolved(owner)
    mine = {k for k in got if k in set(ids) | set(dup)}
    assert len(set(ids)) == 5 and len(mine) == 5, (ids, mine)
    _done(owner)


def test_consultant_frontdesk_estimator_cannot_upload(owner):
    w = tag(owner, "categories", "Wardrobe")
    for em in ("consultant", "frontdesk", "estimator"):
        c = client_for(f"{em}@vvinterio.test")
        g = c.get(f"/spec/flat/{FLAT}")
        assert g.status_code in (401, 403) or g.json()["can_edit"] is False, (em, g.status_code)
        r = upload(c, "flat", FLAT, [("x.jpg", jpg(), "image/jpeg")], category_id=w["id"])
        assert r.status_code in (401, 403), (em, r.status_code)
