import json
from p7_helpers import p7_family

def test_bands_role_visibility(consultant, estimator, owner, suffix):
    for path in ("/bands", "/bands/queue", "/bands/families"):
        assert consultant.get(path).status_code == 403
    assert consultant.post("/bands/classify", json={"limit": 1}).status_code == 403
    b = estimator.get("/bands").json()
    assert "unbanded" in b and "items_total" in b
    f = p7_family(consultant, f"tscheck-p7-band-{suffix}", swaps=0, extra=False)
    pc = consultant.get(f"/families/{f['id']}/price").json()
    s = json.dumps(pc)
    assert "band_meta" not in s and "confidence" not in s and "supplier" not in s.lower()
    for c in (estimator, owner):
        pe = c.get(f"/families/{f['id']}/price").json()
        assert "band_meta" in pe["lines"][0] and pe["rate_book_version"]
