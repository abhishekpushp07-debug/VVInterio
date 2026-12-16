"""FM2 JRN-614 — choose from library, mismatch warning (non-blocking), meeting shows it, undo."""
from conftest import client_for
from fm2_helpers import OWNER_L, meet, mopt, layout_opt, undo, ai_calls
from fm2_lock import fm2_serial  # noqa: F401,E402  (autouse: FM2 suites run one at a time across xdist workers)

OID = "own-bed1-beds-9"  # Bedroom1 · Beds · empty royal option


def test_choose_warn_meeting_undo(designer, owner):
    n_ai = ai_calls()
    before = layout_opt(owner, OWNER_L, OID)
    assert before and before["picture"] is None, before
    r = designer.get("/fm2/library", params={"room": "bedroom", "level": "royal", "kind": "bed", "option": OID})
    assert r.status_code == 200, r.text
    cards = r.json()["cards"]
    assert cards
    warned = next((c for c in cards if c["warnings"]), None)
    pick = warned or cards[0]
    ch = designer.post(f"/fm2/options/{OID}/choose", json={"picture_id": pick["id"]})
    assert ch.status_code == 200, ch.text  # warning never blocks
    assert ch.json()["ok"] and isinstance(ch.json()["warnings"], list)
    try:
        o = mopt(meet(owner, "royal"), OID)
        assert o and o["picture"]["id"] == pick["id"] and o["source"] == "database", o
    finally:
        undo(designer, OID)
    after = layout_opt(owner, OID and OWNER_L, OID)
    assert after["picture"] is None and not after["chosen"]
    assert ai_calls() == n_ai


def test_sales_cannot_choose():
    s = client_for("sales.manager@vvinterio.test")
    assert s.get("/fm2/library").status_code == 403
    assert s.post(f"/fm2/options/{OID}/choose", json={"picture_id": "x"}).status_code == 403
