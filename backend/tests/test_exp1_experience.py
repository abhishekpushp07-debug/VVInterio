# EXP1 — Marine Experience Centre: Owner setting, public config, sitemap, no /api/experience routes
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
PW = "VVstudio#2026"


def login(email):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": PW})
    if r.status_code != 200:
        pytest.skip(f"login failed for {email}")
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {r.json()['token']}"})
    return s


@pytest.fixture(scope="module")
def owner():
    s = login("owner@vvinterio.test")
    before = s.get(f"{BASE_URL}/api/site/content").json().get("settings", {})
    yield s
    # restore per request: marine + empty base, and original public_prices
    s.patch(f"{BASE_URL}/api/site/settings", json={"experience_mode": "marine", "experience_media_base": "",
                                                    "public_prices": bool(before.get("public_prices"))})


def patch(s, body):
    return s.patch(f"{BASE_URL}/api/site/settings", json=body)


# Settings read (owner) — via /api/site/content.settings (GET /api/site/settings is not a route)
class TestSettings:
    def test_get_settings_route(self, owner):
        r = owner.get(f"{BASE_URL}/api/site/settings")
        print("GET /api/site/settings ->", r.status_code)
        c = owner.get(f"{BASE_URL}/api/site/content")
        assert c.status_code == 200
        st = c.json()["settings"]
        assert st["experience_mode"] in ("off", "marine", "all")
        assert "experience_media_base" in st

    @pytest.mark.parametrize("mode", ["off", "marine", "all"])
    def test_valid_modes(self, owner, mode):
        r = patch(owner, {"experience_mode": mode})
        assert r.status_code == 200, r.text
        assert r.json()["experience_mode"] == mode
        pub = requests.get(f"{BASE_URL}/api/public/site?lang=en").json()
        assert pub["experience"]["mode"] == mode

    @pytest.mark.parametrize("mode", ["ON", "Marine", "", "x"])
    def test_invalid_modes(self, owner, mode):
        r = patch(owner, {"experience_mode": mode})
        assert 400 <= r.status_code < 500, (mode, r.status_code)

    @pytest.mark.parametrize("mb,expect", [("https://media.invalid/experience/marine", "https://media.invalid/experience/marine"),
                                           ("https://cdn.example.com/x/", "https://cdn.example.com/x"),
                                           ("/experience/media", "/experience/media"), ("", "")])
    def test_valid_media_base(self, owner, mb, expect):
        r = patch(owner, {"experience_mode": "marine", "experience_media_base": mb})
        assert r.status_code == 200, r.text
        assert r.json()["experience_media_base"] == expect
        pub = requests.get(f"{BASE_URL}/api/public/site?lang=en").json()
        assert pub["experience"] == {"mode": "marine", "media_base": expect}

    @pytest.mark.parametrize("mb", ["javascript:x", "http://media.example.com", "https://a b.com", "//evil.com/x",
                                    "https://evil.com\"><script>", "data:text/html,x", "https://x.com/a?b=1"])
    def test_invalid_media_base(self, owner, mb):
        r = patch(owner, {"experience_media_base": mb})
        assert 400 <= r.status_code < 500, (mb, r.status_code, r.text)

    def test_partial_patch_keeps_public_prices(self, owner):
        pp = owner.get(f"{BASE_URL}/api/site/content").json()["settings"]["public_prices"]
        r = patch(owner, {"experience_mode": "marine"})
        assert r.json()["public_prices"] == pp
        r = patch(owner, {"experience_media_base": "https://media.invalid/experience/marine"})
        assert r.json()["public_prices"] == pp

    def test_off_hides_media_base_publicly(self, owner):
        patch(owner, {"experience_mode": "off", "experience_media_base": "https://media.invalid/experience/marine"})
        pub = requests.get(f"{BASE_URL}/api/public/site?lang=en").json()
        assert pub["experience"] == {"mode": "off", "media_base": ""}
        patch(owner, {"experience_mode": "marine"})

    @pytest.mark.parametrize("email", ["consultant@vvinterio.test", "publisher@vvinterio.test", "frontdesk@vvinterio.test"])
    def test_non_owner_forbidden(self, email):
        s = login(email)
        r = patch(s, {"experience_mode": "all"})
        assert r.status_code == 403, r.status_code

    def test_anon_forbidden(self):
        r = requests.patch(f"{BASE_URL}/api/site/settings", json={"experience_mode": "all"})
        assert r.status_code in (401, 403)


# Sitemap entries only when mode != off
class TestSitemap:
    def test_sitemap_toggle(self, owner):
        patch(owner, {"experience_mode": "off"})
        x = requests.get(f"{BASE_URL}/api/public/sitemap.xml").text
        assert "/experience" not in x
        patch(owner, {"experience_mode": "marine"})
        x = requests.get(f"{BASE_URL}/api/public/sitemap.xml").text
        assert "/experience</loc>" in x and "/experience/marine</loc>" in x


# No backend routes for the experience; health/openapi fine
class TestRoutes:
    @pytest.mark.parametrize("p", ["/api/experience", "/api/experience/marine", "/api/experience/media/x.jpg"])
    def test_no_experience_api(self, p):
        assert requests.get(f"{BASE_URL}{p}").status_code == 404

    def test_openapi_has_no_experience(self):
        r = requests.get(f"{BASE_URL}/api/openapi.json")
        assert r.status_code == 200
        assert not [p for p in r.json()["paths"] if p.startswith("/api/experience")]

    def test_health(self):
        assert requests.get(f"{BASE_URL}/api/health").status_code == 200
