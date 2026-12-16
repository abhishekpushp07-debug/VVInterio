# QA1 zero-spend proof: no provider keys in the test process, AI hosts blocked, fake AI client, and a caught blocked call still fails its test.
import os
import shutil
import socket
import subprocess

import pytest

ALLOW = os.environ.get("VV_ALLOW_PAID_TESTS") == "1"
pytestmark = pytest.mark.skipif(ALLOW, reason="zero-spend guards are off when VV_ALLOW_PAID_TESTS=1")

INNER = '''
import requests


def test_catches_blocked_call():
    try:
        requests.post("https://api.openai.com/v1/chat/completions", json={}, timeout=5)
    except Exception:
        pass  # swallowing the error must not hide the attempt
'''


@pytest.fixture
def root_conftest(request):
    return next(p for p in request.config.pluginmanager.get_plugins() if hasattr(p, "AI_KEYS") and hasattr(p, "BLOCKED"))


def test_no_provider_keys_and_fake_client(root_conftest):
    assert not [k for k in root_conftest.AI_KEYS if os.environ.get(k)]
    import emergentintegrations.llm.chat as chat
    assert chat.LlmChat is root_conftest.FakeChat


def test_ai_host_blocked_before_any_request(root_conftest):
    n = len(root_conftest.BLOCKED)
    with pytest.raises(ConnectionRefusedError):
        socket.getaddrinfo("api.anthropic.com", 443)
    del root_conftest.BLOCKED[n:]  # this test checks the block itself; the autouse guard must not fail it
    socket.getaddrinfo("localhost", 8001)  # other hosts still resolve


def test_caught_blocked_call_still_fails():
    d = "/app/backend/qa1_inner_tmp"
    os.makedirs(d, exist_ok=True)
    try:
        open(f"{d}/test_inner.py", "w").write(INNER)
        env = {k: v for k, v in os.environ.items() if k != "VV_ALLOW_PAID_TESTS" and not k.startswith("PYTEST_XDIST")}
        r = subprocess.run(["python3", "-m", "pytest", "-q", "-n", "0", "-p", "no:cacheprovider", f"{d}/test_inner.py"], cwd="/app/backend",
                           capture_output=True, text=True, timeout=120, env=env)
        assert r.returncode != 0, r.stdout[-500:]
        assert "QA1: test attempted an AI provider call" in r.stdout and "api.openai.com" in r.stdout, r.stdout[-800:]
    finally:
        shutil.rmtree(d, ignore_errors=True)
