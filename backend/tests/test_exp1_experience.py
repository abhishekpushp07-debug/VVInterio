# EXP1/EXP2 — Marine Experience Centre: Owner setting, preview-scoped public config, no sitemap entries, no /api/experience
# All tests share the single site-settings document, so they live in ONE class: xdist --dist loadscope runs them serially.
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
LOCAL = "http://localhost:8001"
PW = "VVstudio#2026"


def login(email):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": PW})
    if r.status_code != 200:
        pytest.skip(f"login failed for {email}")
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {r.json()['token']}"})
    return s


@pytest.fixture(scope="class")
def owner():
    s = login("owner@vvinterio.test")
    before = s.get(f"{BASE_URL}/api/site/content").json().get("settings", {})
    yield s
    s.patch(f"{BASE_URL}/api/site/settings", json={"experience_mode": "marine", "experience_media_base": "",
                                                    "public_prices": bool(before.get("public_prices"))})


def patch(s, body):
    return s.patch(f"{BASE_URL}/api/site/settings", json=body)


def pub(host=None):
    if host:
        e = requests.get(f"{LOCAL}/api/public/site?lang=en", headers={"Host": host}).json()["experience"]
    else:
        e = requests.get(f"{BASE_URL}/api/public/site?lang=en").json()["experience"]
    e.pop("tour_url", None)  # TOUR1 added the hosted tour link; its rules are in e1_tests/test_tscheck_tour1.py
    return e


class TestExperience:
    def test_settings_readable(self, owner):
        st = owner.get(f"{BASE_URL}/api/site/content").json()["settings"]
        assert st["experience_mode"] in ("off", "marine", "all") and "experience_media_base" in st

    @pytest.mark.parametrize("mode", ["off", "marine", "all"])
    def test_valid_modes(self, owner, mode):
        r = patch(owner, {"experience_mode": mode})
        assert r.status_code == 200, r.text
        assert r.json()["experience_mode"] == mode
        assert pub()["mode"] == mode

    @pytest.mark.parametrize("mode", ["ON", "Marine", "", "x"])
    def test_invalid_modes(self, owner, mode):
        assert 400 <= patch(owner, {"experience_mode": mode}).status_code < 500

    @pytest.mark.parametrize("mb,expect", [("https://media.invalid/v1", "https://media.invalid/v1"),
                                           ("https://cdn.example.com/x///", "https://cdn.example.com/x"),
                                           ("https://cdn.example.com", "https://cdn.example.com"), ("", "")])
    def test_valid_media_base(self, owner, mb, expect):
        r = patch(owner, {"experience_mode": "marine", "experience_media_base": mb})
        assert r.status_code == 200, r.text
        assert r.json()["experience_media_base"] == expect
        assert pub() == {"mode": "marine", "media_base": expect, "scope": "preview"}

    @pytest.mark.parametrize("mb", ["javascript:x", "http://media.example.com", "https://a b.com", "//evil.com/x", "/experience/media",
                                    "https://evil.com\"><script>", "data:text/html,x", "https://x.com/a?b=1", "https://x.com/a#f",
                                    "https://user:pw@x.com/a", "https://x.com//a", "https:///x", "https://media.example.com/v1/marine"])
    def test_invalid_media_base(self, owner, mb):
        r = patch(owner, {"experience_media_base": mb})
        assert 400 <= r.status_code < 500, (mb, r.status_code, r.text)

    def test_partial_patch_keeps_public_prices(self, owner):
        pp = owner.get(f"{BASE_URL}/api/site/content").json()["settings"]["public_prices"]
        assert patch(owner, {"experience_mode": "marine"}).json()["public_prices"] == pp
        assert patch(owner, {"experience_media_base": "https://media.invalid/v1"}).json()["public_prices"] == pp

    def test_off_hides_media_base_publicly(self, owner):
        patch(owner, {"experience_mode": "off", "experience_media_base": "https://media.invalid/v1"})
        assert pub() == {"mode": "off", "media_base": "", "scope": "preview"}
        patch(owner, {"experience_mode": "marine", "experience_media_base": ""})

    @pytest.mark.parametrize("host", ["vvinterio.com", "vv-interiors.emergent.host", "evil.preview.emergentagent.com.attacker.io", ""])
    def test_live_hosts_always_off(self, owner, host):
        patch(owner, {"experience_mode": "all", "experience_media_base": "https://media.invalid/v1"})
        assert pub(host or "x") == {"mode": "off", "media_base": "", "scope": "live"}
        patch(owner, {"experience_mode": "marine", "experience_media_base": ""})

    @pytest.mark.parametrize("email", ["consultant@vvinterio.test", "publisher@vvinterio.test", "frontdesk@vvinterio.test"])
    def test_non_owner_forbidden(self, email):
        assert login(email).patch(f"{BASE_URL}/api/site/settings", json={"experience_mode": "all"}).status_code == 403

    def test_anon_forbidden(self):
        assert requests.patch(f"{BASE_URL}/api/site/settings", json={"experience_mode": "all"}).status_code in (401, 403)

    def test_sitemap_never_lists_experience(self, owner):
        for mode in ("off", "marine", "all"):
            patch(owner, {"experience_mode": mode})
            assert "/experience" not in requests.get(f"{BASE_URL}/api/public/sitemap.xml").text
        patch(owner, {"experience_mode": "marine"})

    @pytest.mark.parametrize("p", ["/api/experience", "/api/experience/marine", "/api/experience/media/x.jpg"])
    def test_no_experience_api(self, p):
        assert requests.get(f"{BASE_URL}{p}").status_code == 404

    def test_openapi_has_no_experience(self):
        r = requests.get(f"{BASE_URL}/api/openapi.json")
        assert r.status_code == 200 and not [k for k in r.json()["paths"] if k.startswith("/api/experience")]

    def test_health(self):
        assert requests.get(f"{BASE_URL}/api/health").status_code == 200

    @pytest.mark.parametrize("f,ctype", [("plan/clean.svg", "image/svg+xml"), ("plan/plan.svg", "image/svg+xml"),
                                         ("plan/edit-plan.svg", "image/svg+xml"), ("thumbs/d0.jpg", "image/jpeg"), ("thumbs/d7.jpg", "image/jpeg")])
    def test_static_before_fallback(self, f, ctype):
        r = requests.get(f"{BASE_URL}/experience/{f}")
        assert r.status_code == 200 and r.headers["content-type"].startswith(ctype)
