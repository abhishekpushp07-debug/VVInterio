# HJ2 bundle panel API: Owner only; import refuses when no bundle is shipped. Export/import/revert themselves are covered in test_tscheck_hj2.py (throwaway DB).
import os

from conftest import client_for


def test_bundle_api_is_owner_only():
    for email in ["designer@vvinterio.test", "consultant@vvinterio.test"]:
        c = client_for(email)
        assert c.get("/hj2/bundle").status_code == 403
        assert c.post("/hj2/bundle/import").status_code == 403
        assert c.post("/hj2/bundle/export").status_code == 403


def test_status_and_no_bundle_import(owner):
    import hj2b
    d = owner.get("/hj2/bundle").json()
    assert set(d) >= {"shipped", "shipped_present_here", "library_here", "imports", "job"}
    if not os.path.exists(hj2b.MANIFEST):
        r = owner.post("/hj2/bundle/import")
        assert r.status_code == 404 and r.json()["error"]["code"] == "no_bundle"
