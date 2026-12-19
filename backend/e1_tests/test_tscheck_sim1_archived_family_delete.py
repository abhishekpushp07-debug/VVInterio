import random
from test_tscheck_sim1 import _society, ROOMS


def test_flat_with_only_archived_family_can_be_deleted_and_undone(owner, consultant, suffix):
    sid, towers = _society(owner, suffix)
    b = owner.post(f"/sim/towers/{towers['T1']}/flats", json={"code": "102", "rooms": ROOMS[:2]}).json()["id"]
    m = "9" + "".join(random.SystemRandom().choice("0123456789") for _ in range(9))
    fr = consultant.post("/families", json={"name": f"tscheck-arcfam-{suffix}", "mobile": m, "unit_id": b})
    assert fr.status_code in (200, 201), fr.text
    fid = fr.json()["id"]
    pr = owner.patch(f"/families/{fid}", json={"archived": True})
    assert pr.status_code == 200, pr.text
    r = owner.post(f"/trash/delete/flat/{b}")
    assert r.status_code == 200, f"{r.status_code} {r.text[:300]}"
    assert owner.get(f"/sim/flats/{b}").status_code == 404
    assert owner.post(f"/trash/restore/{r.json()['trash_id']}").status_code == 200
    assert owner.get(f"/sim/flats/{b}").status_code == 200
