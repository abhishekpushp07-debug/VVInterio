import httpx, pytest

B = "http://localhost:8001/api"
PREVIEW_HOST = "vv-interiors--7a7aqah4.preview.emergentagent.com"


@pytest.fixture(scope="module")
def c():
    s = httpx.Client(timeout=30)
    r = s.post(f"{B}/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"})
    assert r.status_code == 200, r.text
    s.headers["Authorization"] = "Bearer " + r.json()["token"]
    yield s
    s.patch(f"{B}/site/settings", json={"experience_mode": "marine", "experience_media_base": ""})


def test_media_base_https_root_only(c):
    for bad in ["http://a.com/x", "https://a.com/x?y=1", "https://a.com/x#f", "https://u:p@a.com/x",
                "https://a.com//x", "//evil.com/x", "/experience/media"]:
        assert c.patch(f"{B}/site/settings", json={"experience_media_base": bad}).status_code == 400, bad
    r = c.patch(f"{B}/site/settings", json={"experience_media_base": "https://media.example.com/lib/"})
    assert r.status_code == 200 and r.json()["experience_media_base"] == "https://media.example.com/lib"
    pub = httpx.get(f"{B}/public/site", headers={"x-forwarded-host": PREVIEW_HOST}).json()["experience"]
    assert pub["media_base"] == "https://media.example.com/lib" and pub["scope"] == "preview"
    assert c.patch(f"{B}/site/settings", json={"experience_media_base": ""}).status_code == 200


def test_live_host_always_off(c):
    assert c.patch(f"{B}/site/settings", json={"experience_mode": "marine"}).status_code == 200
    live = httpx.get(f"{B}/public/site", headers={"x-forwarded-host": "vvinterio.com"}).json()["experience"]
    assert live["mode"] == "off" and live["media_base"] == ""
    prev = httpx.get(f"{B}/public/site", headers={"x-forwarded-host": PREVIEW_HOST}).json()["experience"]
    assert prev["mode"] == "marine"
    assert c.patch(f"{B}/site/settings", json={"experience_mode": "bogus"}).status_code == 400


def test_no_experience_api():
    assert httpx.get(f"{B}/experience").status_code == 404
