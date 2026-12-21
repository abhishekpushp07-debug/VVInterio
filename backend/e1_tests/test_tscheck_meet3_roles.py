"""MEET3 JRN-1872: Estimator/Front desk see confirmed status but cannot POST Create PDF."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
FX = json.load(open("/app/memory/product/sel1/fixture.json"))


def test_restricted_roles_cannot_create_pdf():
    o = client_for("owner@vvinterio.test")
    fid = FX["vv"]["family"] if "family" in FX["vv"] else "64b2b99c2cb9"
    rows = o.get(f"/meet3/families/{fid}/confirmed").json()
    items = rows.get("versions") or rows.get("items") or rows.get("rows") or rows
    vid = items[0]["id"]
    for em in ("estimator@vvinterio.test", "frontdesk@vvinterio.test"):
        c = client_for(em)
        g = c.get(f"/meet3/families/{fid}/confirmed")
        assert g.status_code == 200, (em, g.status_code, g.text[:200])
        p = c.post(f"/meet3/families/{fid}/versions/{vid}/pdf", json={})
        print(em, "GET", g.status_code, "POST", p.status_code, p.text[:120])
        assert p.status_code in (401, 403), (em, p.status_code)
