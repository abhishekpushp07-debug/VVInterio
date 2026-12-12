import re
from p7_helpers import p7_family

def inr(n):
    s = str(n); last = s[-3:]; rest = s[:-3]
    parts = []
    while len(rest) > 2: parts.insert(0, rest[-2:]); rest = rest[:-2]
    if rest: parts.insert(0, rest)
    return ",".join(parts + [last]) if parts else last

def test_narrative_amounts_failure_cache(consultant, suffix):
    f = p7_family(consultant, f"tscheck-p7-nar-{suffix}")
    fid = f["id"]
    p = consultant.get(f"/families/{fid}/price").json()
    n = consultant.post(f"/families/{fid}/price/narrative")
    assert n.status_code == 200
    n = n.json()
    import json
    nums = set()
    def walk(o):
        if isinstance(o, dict): [walk(v) for v in o.values()]
        elif isinstance(o, list): [walk(v) for v in o]
        elif isinstance(o, int): nums.add(o)
    walk(p)
    allowed = {inr(x // 100) for x in nums} | {inr(x) for x in nums}
    for amt in re.findall(r"₹(\d[\d,]*\d|\d)", n["text"] + " " + n.get("summary", "")):
        assert amt in allowed, amt
    rep = consultant.post(f"/families/{fid}/price/narrative").json()
    assert rep["cached"] is True and rep["text"] == n["text"]
    sents = [x for x in re.split(r"(?<=[.!?])\s+", n["text"].strip()) if x]
    assert 3 <= len(sents) <= 4, sents
    fl = consultant.post(f"/families/{fid}/price/narrative", headers={"X-VV-Force-AI-Failure": "1"})
    assert fl.status_code == 200 and "Detailed explanation unavailable" in fl.text and "numbers are final" in fl.text, fl.text[:300]
    assert consultant.get(f"/families/{fid}/price").json()["total"] == p["total"]
    # narrative should be complete sentences (not truncated)
    print("NARR:", n["text"])
    assert n["text"].rstrip().endswith((".", "!", ")")), n["text"]
