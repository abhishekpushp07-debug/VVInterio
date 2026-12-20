# FRESH1 — guards only. Fresh start never runs against this (preview) database: the full wipe → restore proof is e1_tests/fresh1_proof.py on a throwaway Mongo.
from conftest import client_for

ROLES = ["consultant@vvinterio.test", "designer@vvinterio.test", "estimator@vvinterio.test", "frontdesk@vvinterio.test"]


def test_non_owner_roles_get_403():
    for email in ROLES:
        try:
            c = client_for(email)
        except AssertionError:
            continue  # role not seeded here
        assert c.get("/fresh-start").status_code == 403, email
        assert c.post("/fresh-start/run", json={"groups": ["demo"], "societies": [], "phrase": "FRESH START"}).status_code == 403, email
        assert c.post("/fresh-start/runs/x/restore", json={"phrase": "RESTORE"}).status_code == 403, email


def test_owner_preview_lists_groups_societies_and_kept(owner):
    d = owner.get("/fresh-start").json()
    assert [g["key"] for g in d["groups"]] == ["customers", "meetings", "books", "money", "demo", "staff"]
    assert not next(g for g in d["groups"] if g["key"] == "staff")["default"]
    assert d["phrase"] == "FRESH START" and d["keep_days"] == 30
    assert any(s["locked"] and s["reason"].startswith("Built-in") for s in d["societies"])
    assert any(k["label"].startswith("Flat types") and k["count"] > 0 for k in d["kept"])


def test_wrong_phrase_never_starts(owner):
    r = owner.post("/fresh-start/run", json={"groups": ["demo"], "societies": [], "phrase": "fresh start please"})
    assert r.status_code == 400 and r.json()["error"]["code"] == "phrase"
