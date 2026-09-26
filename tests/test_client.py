import json

from conftest import FakeResponse

import epo_ops_cli.core.client as client_mod
from epo_ops_cli.core.client import OpsClient


def _client(home):
    cfg_path = home / "ops_config.json"
    cfg_path.write_text(
        json.dumps({"consumer_key": "  KEY  ", "consumer_secret": "  SECRET  "}),
        encoding="utf-8")
    return OpsClient(cfg_path=str(cfg_path))


def test_credentials_are_stripped(fake_token, isolated_home):
    c = _client(isolated_home)
    assert c.key == "KEY"
    assert c.secret == "SECRET"


def test_token_is_cached(fake_token, isolated_home):
    c = _client(isolated_home)
    assert c._token() == "TESTTOKEN"
    assert c._token() == "TESTTOKEN"
    assert len(fake_token) == 1  # second call reused the cached token


def test_token_refetched_after_expiry(fake_token, isolated_home):
    c = _client(isolated_home)
    c._token()
    c._tok_exp = 0  # force expiry
    c._token()
    assert len(fake_token) == 2


def test_request_sends_bearer_and_parses_quota(isolated_home, monkeypatch, fake_token):
    seen = {}

    def fake_get(url, headers=None, timeout=None):
        seen["url"] = url
        seen["auth"] = headers["Authorization"]
        return FakeResponse(
            text="<x/>",
            headers={"X-Throttling-Control": "inflight-request=0,fair-use=green(100%)"})

    monkeypatch.setattr(client_mod.requests, "get", fake_get)
    c = _client(isolated_home)
    r = c.request("/published-data/search?q=ti%3Dcoffee")
    assert r.status_code == 200
    assert seen["url"].endswith("/published-data/search?q=ti%3Dcoffee")
    assert seen["auth"] == "Bearer TESTTOKEN"
    assert c.quota_state.get("fair-use") == "green(100%"
    log = (isolated_home / "ops_usage.log").read_text(encoding="utf-8")
    assert "/published-data/search" in log
