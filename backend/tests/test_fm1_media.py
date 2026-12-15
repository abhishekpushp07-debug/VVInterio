# FM1 — Films & walkthroughs hub: library, panel paste/toggle, most-specific-wins, embed/health, rooms, analytics, TV tour
import os
import time

import pytest
import requests
from dotenv import dotenv_values

BASE = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL")][0].rstrip("/") + "/api"
PW = dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
OWNER_FAM, OWNER_LAYOUT, P101, P102 = "64591245f038", "34cc6ad467dd", "fa5413d7c1a2", "5e1b33b4d903"
C1102 = "5c8e99951de3"
RAO_FAM, C1102_FAM = "5e1f9f58459d", "1741ed7d2279"  # FM2: your-flat only serves a family's own flats → ask through the owning family
OWNER_TOUR = "ffe76585146a"
SITE = "https://vv-interio-pearl.quick-hare-6379.chatgpt.site/"


def login(email):
    r = requests.post(f"{BASE}/auth/login", json={"email": email, "password": PW})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(scope="module")
def OH():
    return login("owner@vvinterio.test")


@pytest.fixture(scope="module")
def made(OH):
    d = {"tours": [], "links": [], "families": []}  # links: (kind, tid, media, id, level)
    yield d
    for kind, tid, media, mid, lv in d["links"]:
        requests.post(f"{BASE}/fm1/panel/{kind}/{tid}/toggle", headers=OH, json={"media": media, "id": mid, "level": lv, "on": False})
    for t in set(d["tours"]):
        if t != OWNER_TOUR:
            requests.patch(f"{BASE}/fm1/tours/{t}", headers=OH, json={"archived": True})
    for f in d["families"]:
        s = requests.post(f"{BASE}/families/{f}/present", headers=OH).json()
        requests.post(f"{BASE}/present/{s['id']}/end", headers=OH)
        requests.patch(f"{BASE}/families/{f}", headers=OH, json={"archived": True})


def paste(OH, made, kind, tid, url, level):
    r = requests.post(f"{BASE}/fm1/panel/{kind}/{tid}/paste", headers=OH, json={"url": url, "level": level}, timeout=60)
    assert r.status_code == 200, r.text
    d = r.json()
    a = d["added"]
    if a["media"] == "tour":
        made["tours"].append(a["id"])
    made["links"].append((kind, tid, a["media"], a["id"], level))
    return d


def item(d, mid):
    return next(x for x in d["items"] if x["id"] == mid)


class _Library:
    def test_library_lists_tours_and_films(self, OH):
        r = requests.get(f"{BASE}/fm1/library", headers=OH)
        assert r.status_code == 200, r.text
        items = r.json()["items"]
        media = {x["media"] for x in items}
        assert {"tour", "film"} <= media
        ot = next(x for x in items if x["id"] == OWNER_TOUR)
        assert ot["provider"] == "chatgpt.site" and "embed" in ot and ot["plays_for"] >= 6
        assert all("_id" not in x and "plays_for" in x and "provider" in x for x in items)

    def test_library_role_blocked(self):
        h = login("finance.maker@vvinterio.test")
        assert requests.get(f"{BASE}/fm1/library", headers=h).status_code == 403


class _Panel:
    def test_paste_chatgpt_site_creates_and_links(self, OH, made):
        d = paste(OH, made, "flat_type", OWNER_LAYOUT, SITE + "?room=3&t=TEST_fm1a", "minimal")
        a = d["added"]
        assert a["media"] == "tour" and a["embed"]["ok"] is True and a["embed"]["message"] == "Plays inside VV"
        it = item(d, a["id"])
        assert it["provider"] == "chatgpt.site" and it["title"] and "chatgpt.site" not in it["title"], it["title"]
        assert it["ticks"]["minimal"] and not it["ticks"]["general"]
        assert it["plays_for"] >= 6

    def test_paste_same_link_reuses(self, OH, made):
        n0 = len(requests.get(f"{BASE}/fm1/library", headers=OH).json()["items"])
        d = paste(OH, made, "flat_type", OWNER_LAYOUT, SITE + "?room=3&t=TEST_fm1a", "modern")
        n1 = len(d["items"])
        assert n1 == n0
        assert d["added"]["id"] == made["tours"][0]
        it = item(d, d["added"]["id"])
        assert it["ticks"]["minimal"] and it["ticks"]["modern"]

    def test_toggle_off_on(self, OH, made):
        tid = made["tours"][0]
        u = f"{BASE}/fm1/panel/flat_type/{OWNER_LAYOUT}"
        r = requests.post(u + "/toggle", headers=OH, json={"media": "tour", "id": tid, "level": "modern", "on": False})
        assert r.status_code == 200 and not item(r.json(), tid)["ticks"]["modern"]
        g = requests.get(u, headers=OH).json()
        assert not item(g, tid)["ticks"]["modern"] and item(g, tid)["ticks"]["minimal"]
        assert [l["value"] for l in g["levels"]] == ["minimal", "modern", "royal", "general"]
        r = requests.post(u + "/toggle", headers=OH, json={"media": "tour", "id": tid, "level": "royal", "on": True})
        made["links"].append(("flat_type", OWNER_LAYOUT, "tour", tid, "royal"))
        assert item(requests.get(u, headers=OH).json(), tid)["ticks"]["royal"]

    def test_toggle_bad_level_and_target(self, OH, made):
        tid = made["tours"][0]
        r = requests.post(f"{BASE}/fm1/panel/flat_type/{OWNER_LAYOUT}/toggle", headers=OH, json={"media": "tour", "id": tid, "level": "gold", "on": True})
        assert r.status_code == 400
        assert requests.get(f"{BASE}/fm1/panel/flat_type/nope123", headers=OH).status_code == 404
        assert requests.get(f"{BASE}/fm1/panel/planet/x", headers=OH).status_code == 400

    def test_paste_youtube_becomes_film(self, OH, made):
        films = requests.get(f"{BASE}/films", headers=OH).json()
        films = films.get("films", films) if isinstance(films, dict) else films
        f = next(x for x in films if not x.get("archived"))
        d = paste(OH, made, "flat", P102, f"https://youtu.be/{f['video_id']}", "royal")
        assert d["added"]["media"] == "film" and d["added"]["id"] == f["id"]
        assert item(d, f["id"])["ticks"]["royal"]

    def test_paste_http_rejected(self, OH):
        r = requests.post(f"{BASE}/fm1/panel/flat/{P102}/paste", headers=OH, json={"url": "http://example.com", "level": "general"})
        assert r.status_code == 400


class _MostSpecific:
    def test_flat_beats_flat_type(self, OH, made):
        a = made["tours"][0]  # minimal on flat type
        d = paste(OH, made, "flat", P102, SITE + "?room=4&t=TEST_fm1b", "minimal")
        b = d["added"]["id"]
        y102 = requests.get(f"{BASE}/families/{RAO_FAM}/your-flat", headers=OH, params={"unit_id": P102}).json()
        y101 = requests.get(f"{BASE}/families/{OWNER_FAM}/your-flat", headers=OH, params={"unit_id": P101}).json()
        m102 = next(x for x in y102["tours"] if x["level"] == "minimal")
        m101 = next(x for x in y101["tours"] if x["level"] == "minimal")
        assert m102["tour"]["id"] == b and m102["via"] == "flat"
        assert m101["tour"]["id"] == a and m101["via"] == "flat type"
        g101 = next(x for x in y101["tours"] if x["level"] == "general")
        assert g101["tour"]["id"] == OWNER_TOUR
        assert set(m102["tour"]) <= {"id", "title", "type", "provider", "src", "rooms", "embed", "cover", "files"}  # FM1b adds downloadable tour files

    def test_general_flat_link_wins(self, OH, made):
        b = made["tours"][-1]
        requests.post(f"{BASE}/fm1/panel/flat/{P102}/toggle", headers=OH, json={"media": "tour", "id": b, "level": "general", "on": True})
        made["links"].append(("flat", P102, "tour", b, "general"))
        y102 = requests.get(f"{BASE}/families/{RAO_FAM}/your-flat", headers=OH, params={"unit_id": P102}).json()
        assert y102["tours"][0]["tour"]["id"] == b or next(x for x in y102["tours"] if x["level"] == "general")["tour"]["id"] == b
        requests.post(f"{BASE}/fm1/panel/flat/{P102}/toggle", headers=OH, json={"media": "tour", "id": b, "level": "general", "on": False})
        y102 = requests.get(f"{BASE}/families/{RAO_FAM}/your-flat", headers=OH, params={"unit_id": P102}).json()
        assert next(x for x in y102["tours"] if x["level"] == "general")["tour"]["id"] == OWNER_TOUR

    def test_no_link_empty(self, OH):
        y = requests.get(f"{BASE}/families/{C1102_FAM}/your-flat", headers=OH, params={"unit_id": C1102}).json()
        assert y["tours"] == [], y["tours"]


class _EmbedHealth:
    def test_blocked_site(self, OH, made):
        r = requests.post(f"{BASE}/fm1/tours", headers=OH, json={"url": "https://github.com/?t=TEST_fm1", "title": "TEST_github"}, timeout=60)
        assert r.status_code == 200, r.text
        t = r.json()
        made["tours"].append(t["id"])
        assert t["embed"]["ok"] is False
        assert t["embed"]["message"] == "This site blocks playing inside other apps — it will open full screen"

    def test_404_is_broken(self, OH, made):
        r = requests.post(f"{BASE}/fm1/tours", headers=OH, json={"url": "https://httpbin.org/status/404", "title": "TEST_404"}, timeout=60)
        assert r.status_code == 200, r.text
        t = r.json()
        made["tours"].append(t["id"])
        if t["health"]["status"] in (502, 503, 0):
            pytest.skip(f"httpbin unavailable: {t['health']}")
        assert t["health"]["ok"] is False
        br = requests.get(f"{BASE}/fm1/broken", headers=OH).json()
        assert any(x["id"] == t["id"] for x in br["broken"])

    def test_youtube_rejected_on_tours(self, OH):
        r = requests.post(f"{BASE}/fm1/tours", headers=OH, json={"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"})
        assert r.status_code == 400

    def test_check_all(self, OH):
        r = requests.post(f"{BASE}/fm1/broken/check", headers=OH, timeout=200)
        assert r.status_code == 200, r.text
        d = r.json()
        assert "broken" in d and d["last_check"]


class _RoomsAnalytics:
    def test_rooms_relative(self, OH, made):
        tid = made["tours"][0]
        r = requests.patch(f"{BASE}/fm1/tours/{tid}", headers=OH, json={"rooms": [{"name": "Living", "url": "?room=1"}, {"name": "Kitchen", "url": "room=2"}]})
        assert r.status_code == 200, r.text
        rooms = r.json()["rooms"]
        assert rooms[0]["url"] == SITE + "?room=1" and rooms[0]["src"] == SITE + "?room=1"
        assert rooms[1]["url"] == SITE + "?room=2"
        lib = requests.get(f"{BASE}/fm1/library", headers=OH).json()["items"]
        assert next(x for x in lib if x["id"] == tid)["rooms"][0]["name"] == "Living"

    def test_open_watch_analytics(self, OH, made):
        tid = made["tours"][0]
        before = next(x for x in requests.get(f"{BASE}/fm1/analytics", headers=OH).json()["rows"] if x["id"] == tid)
        assert requests.post(f"{BASE}/fm1/media/tour/{tid}/open", headers=OH).status_code == 200
        assert requests.post(f"{BASE}/fm1/media/tour/{tid}/watch", headers=OH, json={"seconds": 30}).status_code == 200
        assert requests.post(f"{BASE}/fm1/media/tour/{tid}/watch", headers=OH, json={"seconds": 999}).status_code in (400, 422)
        after = next(x for x in requests.get(f"{BASE}/fm1/analytics", headers=OH).json()["rows"] if x["id"] == tid)
        assert after["opens"] == before["opens"] + 1
        assert round(after["minutes"] - before["minutes"], 1) == 0.5


class _Tv:
    def test_tv_tour_state(self, OH, made):
        tid = made["tours"][0]
        s = requests.post(f"{BASE}/meetings/start", headers=OH, json={"place": "Office"}).json()
        made["families"].append(s["family_id"])
        sid = s["id"] if "id" in s else s["sid"]
        code = requests.post(f"{BASE}/present/{sid}/tv", headers=OH).json()["code"]
        tok = requests.post(f"{BASE}/public/tv/claim", json={"code": code}).json()["token"]
        r = requests.patch(f"{BASE}/present/{sid}", headers=OH, json={"tour": {"tour_id": tid, "room": "Living"}})
        assert r.status_code == 200, r.text
        st = requests.get(f"{BASE}/public/tv/state", params={"token": tok}).json()
        assert st["tour"]["room"] == "Living" and st["tour"]["src"] == SITE + "?room=1" and st["tour"]["embed_ok"] is True and st["tour"]["title"]
        requests.patch(f"{BASE}/present/{sid}", headers=OH, json={"tour": {}})
        st = requests.get(f"{BASE}/public/tv/state", params={"token": tok}).json()
        assert not st.get("tour")


# The classes above share module state (made['tours'][0] is the flat-type tour created in _Panel). xdist --dist loadscope
# splits test classes across workers, so they run as ONE class to keep that order on one worker.
class TestFM1Media(_Tv, _RoomsAnalytics, _EmbedHealth, _MostSpecific, _Panel, _Library):  # pytest collects bases last-first
    pass
