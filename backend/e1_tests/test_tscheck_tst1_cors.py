# TST1 REQ-2015: error responses carry CORS headers for allowed origins — including unhandled 500s (ServerErrorMiddleware sits outside CORSMiddleware)
import asyncio
import os
import sys

import httpx

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from conftest import BASE  # noqa: E402

ORIGIN = "http://localhost:8081"


def test_unhandled_500_has_cors_headers():
    import server

    async def boom():
        raise RuntimeError("tst1 boom")

    if not any(getattr(r, "path", "") == "/api/__tst1_boom" for r in server.app.router.routes):
        server.app.add_api_route("/api/__tst1_boom", boom, include_in_schema=False)

    async def go():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app, raise_app_exceptions=False), base_url="http://t") as c:
            return await c.get("/api/__tst1_boom", headers={"Origin": ORIGIN})

    r = asyncio.run(go())
    assert r.status_code == 500 and r.json()["error"]["code"] == "server_error", r.text
    assert r.headers.get("access-control-allow-origin") in (ORIGIN, "*"), dict(r.headers)
    assert r.headers.get("x-correlation-id")


def test_handled_errors_have_cors_headers_live():
    for path, code in (("/auth/me", 401), ("/no-such-route-tst1", 404), ("/public/share/not-a-token", None)):
        r = httpx.get(f"{BASE}{path}", headers={"Origin": ORIGIN}, timeout=30)
        assert r.status_code >= 400 and (code is None or r.status_code == code), (path, r.status_code)
        assert r.headers.get("access-control-allow-origin") in (ORIGIN, "*"), (path, dict(r.headers))
