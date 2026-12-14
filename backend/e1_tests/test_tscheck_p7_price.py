import time
from p7_helpers import p7_family

def test_price_structure_and_speed(consultant, suffix):
    f = p7_family(consultant, f"tscheck-p7-price-{suffix}")
    p = consultant.get(f"/families/{f['id']}/price").json()
    assert p["label"] == "GST extra"
    assert all(x["room"] != "Balcony" for x in p["lines"])
    ret = [x for x in p["lines"] if x["kind"] == "retained"]
    assert ret and all(x["amount"] == {"low": 0, "high": 0} for x in ret)
    sw = [x for x in p["lines"] if x["kind"] == "swap"]
    assert len(sw) == 2 and all(x["change"]["low"] == x["amount"]["low"] - x["base"]["low"] for x in sw)
    assert any(x["kind"] == "extra" for x in p["lines"])
    assert sum(x["amount"]["low"] for x in p["lines"]) == p["subtotal"]["low"]
    assert sum(x["amount"]["high"] for x in p["lines"]) == p["subtotal"]["high"]
    assert sum(v["low"] for v in p["by_room"].values()) == p["subtotal"]["low"]
    assert "by_category" in p or "categories" in p, list(p.keys())
    ts = []
    for _ in range(5):
        t = time.monotonic(); assert consultant.get(f"/families/{f['id']}/price").status_code == 200; ts.append(time.monotonic() - t)
    assert sorted(ts)[2] < 0.8, ts
