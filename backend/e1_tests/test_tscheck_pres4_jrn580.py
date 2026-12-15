"""PRES4 JRN-580 retest — narrative + payment comfort gated to sales staff; Estimator keeps Price bands."""
import pytest
from conftest import client_for

FAM = "64591245f038"
MSG = "Only sales staff can see prices"


@pytest.fixture(scope="module")
def who():
    return {k: client_for(f"{k}@vvinterio.test") for k in
            ("owner", "sales.manager", "consultant", "designer", "publisher", "frontdesk", "estimator")}


@pytest.mark.parametrize("k", ["estimator", "designer", "frontdesk", "publisher"])
def test_denied(who, k):
    r = who[k].post(f"/families/{FAM}/price/narrative", json={}, headers={"X-VV-Force-AI-Failure": "1"})
    assert r.status_code == 403 and r.json()["error"]["message"] == MSG, r.text
    r = who[k].get(f"/families/{FAM}/payment-comfort")
    assert r.status_code == 403 and r.json()["error"]["message"] == MSG, r.text


@pytest.mark.parametrize("k", ["owner", "sales.manager", "consultant"])
def test_allowed_payment_comfort(who, k):
    r = who[k].get(f"/families/{FAM}/payment-comfort")
    assert r.status_code == 200, r.text


def test_estimator_bands_and_pricing(who):
    assert who["estimator"].get(f"/families/{FAM}/price").status_code == 200
    assert who["estimator"].get(f"/families/{FAM}/pricing").status_code == 403


def test_narrative_allowed(who):
    for k in ("owner", "consultant"):
        assert who[k].post(f"/families/{FAM}/price/narrative", json={}, headers={"X-VV-Force-AI-Failure": "1"}).status_code == 200, k
    # free test hook: no paid AI call
    r = who["sales.manager"].post(f"/families/{FAM}/price/narrative", json={}, headers={"X-VV-Force-AI-Failure": "1"})
    assert r.status_code == 200, r.text
