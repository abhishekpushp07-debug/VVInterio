import json
from conftest import client_for


def ask(c, msg, **kw):
    r = c.post("/helper/ask", json={"message": msg, **kw})
    assert r.status_code == 200
    evs = [json.loads(l[6:]) for l in r.text.splitlines() if l.startswith("data: ")]
    return evs[-1]


def test_helper_nonsense_failure_history():
    c = client_for("frontdesk@vvinterio.test")
    last = ask(c, "zzqxv blorptangle wibbly")
    assert last["text"] == "I couldn't find a matching design in the catalogue"
    last = ask(c, "wardrobe", simulate_failure=True)
    assert last["error"] == "Live Helper is unavailable right now — try again"
    msgs = client_for("frontdesk@vvinterio.test").get("/helper/messages").json()["messages"]
    assert any("zzqxv" in m["text"] for m in msgs)


def test_helper_real_cards(owner):
    c = client_for("frontdesk@vvinterio.test")
    last = ask(c, "Show me a false ceiling design")
    assert "done" in last, last
    for card in last["cards"]:
        assert owner.get(f"/library/items/{card['key']}").status_code == 200
    assert last["cards"], last["text"]
