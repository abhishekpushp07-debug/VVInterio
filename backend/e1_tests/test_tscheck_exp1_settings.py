# RETIRED (EXP2, 16 Dec 2026): EXP1 behaviour superseded by REQ-1074..1078 — sitemap never lists /experience, localhost is
# live scope (always Off), same-site and '/marine'-suffixed media bases are rejected. Replaced by test_tscheck_exp2_settings.py
# and backend/tests/test_exp1_experience.py (EXP2 rules).
import pytest

pytestmark = pytest.mark.skip(reason="superseded by EXP2 (test_tscheck_exp2_settings.py)")

import subprocess, httpx, pytest

B = "http://localhost:8001/api"


@pytest.fixture(scope="module")
def c():
    s = httpx.Client(timeout=30)
    r = s.post(f"{B}/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"})
    assert r.status_code == 200, r.text
    s.headers["Authorization"] = "Bearer " + r.json()["token"]
    yield s
    s.patch(f"{B}/site/settings", json={"experience_mode": "marine", "experience_media_base": ""})


def test_switch_off_hides_sitemap(c):
    assert c.patch(f"{B}/site/settings", json={"experience_mode": "off"}).status_code == 200
    assert httpx.get(f"{B}/public/site").json()["experience"]["mode"] == "off"
    assert "/experience" not in httpx.get(f"{B}/public/sitemap.xml").text
    assert c.patch(f"{B}/site/settings", json={"experience_mode": "marine"}).status_code == 200
    assert "/experience/marine" in httpx.get(f"{B}/public/sitemap.xml").text


def test_media_base_validation(c):
    r = c.patch(f"{B}/site/settings", json={"experience_media_base": "https://media.example.com/experience/marine/"})
    assert r.status_code == 200 and r.json()["experience_media_base"] == "https://media.example.com/experience/marine"
    assert httpx.get(f"{B}/public/site").json()["experience"]["media_base"] == "https://media.example.com/experience/marine"
    for bad in ["//evil.com/x", "https://a.com//x", "/a//b", "http://a.com/x"]:
        assert c.patch(f"{B}/site/settings", json={"experience_media_base": bad}).status_code == 400, bad
    assert c.patch(f"{B}/site/settings", json={"experience_media_base": ""}).status_code == 200


def test_no_experience_api_no_new_deps():
    assert httpx.get(f"{B}/experience").status_code == 404
    assert httpx.get(f"{B}/experience/media/c0.jpg").status_code == 404
    d = subprocess.run(["git", "-C", "/app", "diff", "969b57c", "--", "frontend/package.json"], capture_output=True, text=True).stdout
    added = [l for l in d.splitlines() if l.startswith("+") and not l.startswith("+++")]
    assert not added, added
