"""VB1 retest: test-only boards (UVB1M / uitest) stay out of Vibe search, usage counts and the Vibe Board list."""


def test_usage_has_no_test_only_boards(owner):
    r = owner.get("/vb1/usage")
    assert r.status_code == 200, r.text
    keys = list(r.json()["usage"].keys())
    assert not [k for k in keys if k.upper().startswith("UVB1") or "uitest" in k.lower()], keys


def test_search_hides_moonlight(owner):
    for q in ("Moonlight", "UVB1M", "uitest"):
        r = owner.get("/vb1/search", params={"q": q})
        assert r.status_code == 200, r.text
        codes = [x.get("code", "") for x in r.json().get("results", [])]
        assert not [c for c in codes if c.upper().startswith("UVB1")], (q, codes)


def test_boards_list_has_no_test_only(owner):
    r = owner.get("/vb1/boards")
    assert r.status_code == 200
    assert "UVB1M" not in r.text and "uitest" not in r.text.lower()
