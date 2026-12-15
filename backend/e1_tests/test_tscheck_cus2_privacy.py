import httpx
import pytest

from conftest import BASE, client_for
from cus2_helpers import PAY, new_family


@pytest.fixture(scope="module")
def setup(owner):
    fid = new_family(owner, "priv")
    owner.put(f"/cus2/families/{fid}/deal", json={"value": 777000, "milestones": []})
    p = owner.post(f"/cus2/families/{fid}/payments", json=dict(PAY, amount=12345)).json()
    a = owner.post(f"/cus2/families/{fid}/agreements").json()
    return fid, p, a


@pytest.mark.parametrize("email", ["estimator@vvinterio.test", "frontdesk@vvinterio.test", "designer@vvinterio.test"])
def test_other_roles_403(setup, email):
    fid, p, a = setup
    c = client_for(email)
    calls = [("get", f"/cus2/families/{fid}/money"), ("put", f"/cus2/families/{fid}/deal"), ("post", f"/cus2/families/{fid}/payments"),
             ("get", f"/cus2/payments/{p['id']}/receipt.pdf"), ("post", f"/cus2/payments/{p['id']}/cancel"),
             ("get", f"/cus2/agreements/{a['id']}/pdf"), ("post", f"/cus2/families/{fid}/agreements"), ("get", "/cus2/summary"), ("get", "/cus2/settings")]
    for m, u in calls:
        r = getattr(c, m)(u, **({"json": {}} if m in ("put", "post") else {}))
        assert r.status_code == 403, (email, u, r.status_code)
    fam = c.get(f"/families/{fid}")
    if fam.status_code == 200:
        assert p["receipt_no"] not in fam.text and "7,77,000" not in fam.text and "777000" not in fam.text
    docs = c.get(f"/cus/families/{fid}/docs")
    if docs.status_code == 200:
        assert '"Agreement"' not in docs.text or "signed" not in docs.text.lower()


def test_signed_out_401(setup):
    fid, p, a = setup
    for u in [f"/cus2/families/{fid}/money", f"/cus2/payments/{p['id']}/receipt.pdf", "/cus2/summary"]:
        assert httpx.get(BASE + u).status_code == 401


def test_owner_consultant_see_summary(setup, owner, consultant):
    fid, _, _ = setup
    for c in (owner, consultant):
        lab = c.get("/cus2/summary").json()["families"][fid]["label"]
        assert lab == "Paid ₹12,345 of ₹7,77,000"
