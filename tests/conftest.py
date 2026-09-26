import json

import pytest

import epo_ops_cli.core.client as client_mod


class FakeResponse:
    """Minimal stand-in for requests.Response."""

    def __init__(self, text="", status_code=200, headers=None, json_data=None):
        self.text = text
        self.status_code = status_code
        self.headers = headers or {}
        self.content = text.encode("utf-8")
        self._json = json_data

    def json(self):
        if self._json is not None:
            return self._json
        return json.loads(self.text)

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError("HTTP%d" % self.status_code)


@pytest.fixture
def isolated_home(tmp_path, monkeypatch):
    """Point the client module's config/log paths into a temp directory."""
    home = tmp_path / ".epo"
    home.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(client_mod, "HOME_DIR", str(home))
    monkeypatch.setattr(client_mod, "CFG", str(home / "ops_config.json"))
    monkeypatch.setattr(client_mod, "LOG", str(home / "ops_usage.log"))
    return home


@pytest.fixture
def fake_token(monkeypatch):
    """Stub the OAuth token endpoint; returns the list of auth calls made."""
    calls = []

    def fake_post(url, data=None, headers=None, timeout=None):
        calls.append(url)
        return FakeResponse(json_data={"access_token": "TESTTOKEN", "expires_in": 1200})

    monkeypatch.setattr(client_mod.requests, "post", fake_post)
    return calls
