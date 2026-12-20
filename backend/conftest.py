"""Paid-AI gate for every backend test (tests/, e1_tests/): unless VV_ALLOW_PAID_TESTS=1, a test is skipped at the first request that could call
the Emergent LLM key — the request is never sent. Test hooks that fail before any AI call (force-failure headers, simulate_failure) still run."""
import json
import os
import re

import pytest

ALLOW = os.environ.get("VV_ALLOW_PAID_TESTS") == "1"
os.environ["VV_FAKE_STORE"] = "1"
try:  # disk guard: a big test run waits (and logs why) while the shared disk has < 1.5 GB free
    import sys as _sys
    _sys.path.insert(0, "/app/backend")
    __import__("diskguard").wait_sync("pytest")
except ImportError:
    pass  # STO3: test processes and fixtures write to the fake store only (never Emergent / Supabase)


def _hdr(h, name):
    return any(k.lower() == name for k in (h or {}))


def _sim(h, body):
    try:
        return bool(json.loads(body or b"{}").get("simulate_failure"))
    except (ValueError, AttributeError):
        return False


PAID = [(r"/api/helper/ask$", "Live Helper", _sim),
        (r"/api/bands/items/.+/classify$", "AI price band", lambda h, b: _hdr(h, "x-vv-force-ai-failure")),
        (r"/api/bands/classify$", "AI price band job", None),
        (r"/api/families/[^/]+/price/narrative$", "AI price explanation", lambda h, b: _hdr(h, "x-vv-force-ai-failure")),
        (r"/api/growth/waves$", "Growth wave", None),
        (r"/api/growth/waves/[^/]+/resume$", "Growth wave resume", None),
        (r"/api/growth/auto-resume/tick$", "Growth auto-resume", None),
        (r"/api/editorial/generate$", "Editorial image job", None),
        (r"/api/vv/pdfs/[^/]+/ai/run$", "PDF2 Improve with AI", None),
        (r"/api/editorial/[^/]+/images/[^/]+/retry$", "Editorial image", lambda h, b: _hdr(h, "x-vv-force-gen-failure"))]


def gate(method, url, headers=None, body=None):
    if ALLOW or str(method).upper() != "POST":
        return
    path = re.sub(r"[?#].*$", "", str(url))
    for rx, name, safe in PAID:
        if re.search(rx, path) and not (safe and safe(headers, body)):
            pytest.skip(f"PAID AI — '{name}' can call the Emergent LLM key; set VV_ALLOW_PAID_TESTS=1 (and the Owner switch in /api/paid-ai) to run")


def _body(kw):
    if kw.get("json") is not None:
        return json.dumps(kw["json"]).encode()
    d = kw.get("data") or kw.get("content")
    return d.encode() if isinstance(d, str) else d if isinstance(d, bytes) else None


def _tag_local(url, headers):
    if "localhost:8001" in str(url) or "127.0.0.1:8001" in str(url):
        headers["X-VV-Test"] = "tscheck"  # SUPA1: the server writes this run's Supabase files under tscheck/


def _supa1_sweep():
    """SUPA1: remove this run's Supabase test objects (server deletes under tscheck/ only)."""
    try:
        import httpx
        from dotenv import dotenv_values
        pw = dotenv_values("/app/backend/.env").get("SEED_STAFF_PASSWORD")
        t = httpx.post("http://localhost:8001/api/auth/login", json={"email": "owner@vvinterio.test", "password": pw}, timeout=30).json().get("token")
        if t:
            httpx.post("http://localhost:8001/api/storage/supabase/sweep-tests", headers={"Authorization": f"Bearer {t}"}, timeout=120)
    except Exception:  # noqa: BLE001 — cleanup must never fail a run
        pass


def pytest_configure(config):
    import httpx as _hx
    import requests as _rq
    _rs = _rq.Session.request

    def _rtag(self, method, url, *a, **kw):
        kw["headers"] = dict(kw.get("headers") or {})
        _tag_local(url, kw["headers"])
        return _rs(self, method, url, *a, **kw)
    _rq.Session.request = _rtag
    for _cls in (_hx.Client, _hx.AsyncClient):
        _orig = _cls.send

        def _wrap(o):
            def s(self, request, *a, **kw):
                if "localhost:8001" in str(request.url) or "127.0.0.1:8001" in str(request.url):
                    request.headers["X-VV-Test"] = "tscheck"
                return o(self, request, *a, **kw)
            return s
        _cls.send = _wrap(_orig)
    if ALLOW:
        return
    import urllib.request

    import httpx
    import requests

    send = requests.Session.request

    def req(self, method, url, *a, **kw):
        gate(method, url, kw.get("headers"), _body(kw))
        if AI_URL.search(str(url)) and not ALLOW:
            BLOCKED.append(str(url)[:80])
            raise ConnectionRefusedError("QA1: outbound AI provider access is blocked in tests")
        kw.setdefault("timeout", 240)  # QA1: a request with no timeout once hung a whole xdist worker
        return send(self, method, url, *a, **kw)
    requests.Session.request = req

    for cls in (httpx.Client, httpx.AsyncClient):
        orig = cls.send

        def wrap(orig):
            def s(self, request, *a, **kw):
                gate(request.method, request.url, dict(request.headers), request.content if hasattr(request, "_content") else None)
                return orig(self, request, *a, **kw)
            return s
        cls.send = wrap(orig)

    op = urllib.request.OpenerDirector.open

    def uopen(self, fullurl, data=None, *a, **kw):
        if isinstance(fullurl, urllib.request.Request):
            gate(fullurl.get_method(), fullurl.full_url, dict(fullurl.header_items()), fullurl.data)
        else:
            gate("POST" if data is not None else "GET", fullurl, None, data)
        return op(self, fullurl, data, *a, **kw)
    urllib.request.OpenerDirector.open = uopen


# ---------- QA1 zero-spend: no provider keys, AI hosts blocked, fake AI client (unless VV_ALLOW_PAID_TESTS=1) ----------
AI_HOST = re.compile(r"(^|\.)(api\.openai\.com|api\.anthropic\.com|generativelanguage\.googleapis\.com|aiplatform\.googleapis\.com|fal\.run|fal\.ai|llm\.emergentagent\.com)$", re.I)
AI_URL = re.compile(r"emergentagent\.com/llm|/v1/chat/completions|/v1/messages\b", re.I)  # the Universal Key proxy shares its host with object storage: match the path
AI_KEYS = ("EMERGENT_LLM_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY", "FAL_KEY")
BLOCKED = []


class FakeChat:
    """Stands in for emergentintegrations LlmChat in the test process: canned text, never a network call."""
    def __init__(self, *a, **kw):
        pass

    def with_model(self, *a, **kw):
        return self

    def with_params(self, *a, **kw):
        return self

    async def send_message(self, *a, **kw):
        return "FAKE AI RESPONSE (test)"


def _zero_spend():
    import socket
    os.environ["VV_TESTS"] = "1"  # VIBE2: vibe2_ai.guard refuses under tests
    for k in AI_KEYS:
        os.environ.pop(k, None)
    real = socket.getaddrinfo

    def guarded(host, *a, **kw):
        if host and AI_HOST.search(str(host)):
            BLOCKED.append(str(host))
            raise ConnectionRefusedError(f"QA1: outbound AI provider access is blocked in tests ({host})")
        return real(host, *a, **kw)
    socket.getaddrinfo = guarded
    try:
        import emergentintegrations.llm.chat as chat
        chat.LlmChat = FakeChat
    except ImportError:
        pass


if not ALLOW:
    _zero_spend()


@pytest.fixture(autouse=True)
def _fresh_random():
    """TST1: image fixtures seed the global random; re-seed per test so 'random' test mobiles never repeat across runs (409 already registered)."""
    import random
    random.seed()
    yield


@pytest.fixture(autouse=True)
def _no_blocked_ai_call():
    """A blocked AI call fails the test even when the test itself catches the exception."""
    n = len(BLOCKED)
    yield
    if len(BLOCKED) > n:
        pytest.fail(f"QA1: test attempted an AI provider call: {BLOCKED[n:]}", pytrace=False)


def _vibe2_calls():
    from pymongo import MongoClient
    from dotenv import dotenv_values
    env = dotenv_values("/app/backend/.env")
    return MongoClient(env["MONGO_URL"])[env["DB_NAME"]].ai_calls.count_documents({"$or": [{"kind": {"$in": ["vibe2_image", "vibe3_image", "mbr6_image", "mbr6b_image"]}}, {"kind": "pdf_ai", "mock": {"$ne": True}}]})  # REQ-1546: vibe3 too; REQ-1584: mbr6; BC2c: mbr6b


VIBE2_AT_START = _vibe2_calls()  # VIBE2 (REQ-1540): tests can never call the vibe2 image path, even with VV_ALLOW_PAID_TESTS=1


def pytest_sessionfinish(session):
    if not hasattr(session.config, "workerinput"):
        _supa1_sweep()
    if not hasattr(session.config, "workerinput") and _vibe2_calls() > VIBE2_AT_START:
        session.exitstatus = 1
        print(f"\nVIBE2: tests added vibe2_image ai_calls rows ({_vibe2_calls() - VIBE2_AT_START}) — failing the run")
