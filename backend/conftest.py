"""Paid-AI gate for every backend test (tests/, e1_tests/): unless VV_ALLOW_PAID_TESTS=1, a test is skipped at the first request that could call
the Emergent LLM key — the request is never sent. Test hooks that fail before any AI call (force-failure headers, simulate_failure) still run."""
import json
import os
import re

import pytest

ALLOW = os.environ.get("VV_ALLOW_PAID_TESTS") == "1"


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


def pytest_configure(config):
    if ALLOW:
        return
    import urllib.request

    import httpx
    import requests

    send = requests.Session.request

    def req(self, method, url, *a, **kw):
        gate(method, url, kw.get("headers"), _body(kw))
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
