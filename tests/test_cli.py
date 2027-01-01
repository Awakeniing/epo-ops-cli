import io
import json

import pytest

import epo_ops_cli.cli as cli_mod
from conftest import FakeResponse
from epo_ops_cli import cli

SEARCH_XML = """<?xml version="1.0" encoding="UTF-8"?>
<ops:exchange-documents xmlns:ops="http://www.epo.org/ops" total-result-count="245">
  <exchange-document country="EP" doc-number="4741742" kind="A1">
    <bibliographic-data>
      <publication-reference document-id-type="docdb"><document-id><country>EP</country><doc-number>4741742</doc-number><kind>A1</kind><date>2024-10-02</date></document-id></publication-reference>
      <invention-title lang="en">Ice maker</invention-title>
      <parties><applicants><applicant><applicant-name><name></name></applicant-name></applicant><applicant><applicant-name><name>LG ELECTRONICS INC</name></applicant-name></applicant></applicants></parties>
    </bibliographic-data>
    <abstract lang="en"><p>An ice maker with a heating wire.</p></abstract>
  </exchange-document>
</ops:exchange-documents>
"""

CITED_XML = """<?xml version="1.0" encoding="UTF-8"?>
<ops:search-result xmlns:ops="http://www.epo.org/ops" total-result-count="7">
  <ops:result>
    <ops:publication-reference document-id-type="epodoc"><document-id><doc-number>12345678</doc-number></document-id></ops:publication-reference>
    <ops:publication-reference document-id-type="epodoc"><document-id><doc-number>23456789</doc-number></document-id></ops:publication-reference>
  </ops:result>
</ops:search-result>
"""

ABSTRACT_XML = """<?xml version="1.0" encoding="UTF-8"?>
<ops:ops-document xmlns:ops="http://www.epo.org/ops">
  <exchange-document country="EP" doc-number="1000000" kind="A1">
    <abstract lang="en"><p>A capsule for beverages.</p></abstract>
  </exchange-document>
</ops:ops-document>
"""

CLAIMS_XML = """<?xml version="1.0" encoding="UTF-8"?>
<ops:ops-document xmlns:ops="http://www.epo.org/ops">
  <exchange-document country="EP" doc-number="4741742" kind="A1">
    <claims><claim number="1"><claimText>A capsule for beverages.</claimText></claim></claims>
  </exchange-document>
</ops:ops-document>
"""

FAMILY_XML = """<?xml version="1.0" encoding="UTF-8"?>
<ops:family xmlns:ops="http://www.epo.org/ops">
  <ops:family-member>
    <ops:publication-reference document-id-type="epodoc"><document-id><country>EP</country><doc-number>4741742</doc-number><kind>A1</kind></document-id></ops:publication-reference>
  </ops:family-member>
  <ops:family-member>
    <ops:publication-reference document-id-type="epodoc"><document-id><country>WO</country><doc-number>2026043048</doc-number><kind>A1</kind></document-id></ops:publication-reference>
  </ops:family-member>
</ops:family>
"""

LEGAL_XML = """<?xml version="1.0" encoding="UTF-8"?>
<ops:world-patent-data xmlns:ops="http://ops.epo.org" xmlns="http://www.epo.org/exchange">
  <ops:patent-family legal="true" total-result-count="2">
    <ops:family-member family-id="75975471">
      <legal code="STAA" desc="STATUS INFORMATION ON THE STATUS">
        <pre line="00001">STATUS: REQUEST FOR EXAMINATION WAS MADE</pre>
      </legal>
    </ops:family-member>
    <ops:family-member family-id="75975471">
      <legal code="PUAI" desc="PUBLIC REFERENCE UNDER ARTICLE 153(3)">
        <pre line="00002">ORIGINAL CODE: 0009012</pre>
      </legal>
    </ops:family-member>
  </ops:patent-family>
</ops:world-patent-data>
"""


class FakeOps:
    """Stand-in for OpsClient serving canned XML per endpoint."""

    def __init__(self, cfg_path=None):
        pass

    def request(self, path, data=None, headers=None, timeout=90):
        if "/family/" in path:
            return FakeResponse(text=FAMILY_XML)
        if "/legal/" in path:
            return FakeResponse(text=LEGAL_XML)
        if "/claims" in path or "/description" in path:
            return FakeResponse(text=CLAIMS_XML)
        if "/abstract" in path and data is not None:
            return FakeResponse(text=ABSTRACT_XML)
        if "/published-data/search" in path:
            xml = SEARCH_XML if "abstract,biblio" in path else CITED_XML
            return FakeResponse(text=xml)
        return FakeResponse(text="", status_code=404)

    def usage(self):
        return {"totalQuota": 1000, "usedQuota": 42}


@pytest.fixture
def env(monkeypatch, isolated_home, capsys):
    """Run the real CLI against canned XML; returns run(argv) -> (code, out, err)."""
    cfg = isolated_home / "ops_config.json"
    cfg.write_text(json.dumps({"consumer_key": "K", "consumer_secret": "S"}),
                   encoding="utf-8")
    monkeypatch.setattr(cli_mod, "HOME_CFG", str(cfg))
    monkeypatch.setattr("epo_ops_cli.core.client.OpsClient", FakeOps)

    def run(argv):
        try:
            cli.main(argv)
            code = 0
        except SystemExit as e:
            code = e.code
        captured = capsys.readouterr()
        return code, captured.out, captured.err

    return run


@pytest.fixture
def existing_config(isolated_home, monkeypatch):
    cfg = isolated_home / "ops_config.json"
    cfg.write_text('{"consumer_key": "old-key", "consumer_secret": "old-secret"}\n',
                   encoding="utf-8")
    monkeypatch.setattr(cli_mod, "HOME_DIR", str(isolated_home))
    monkeypatch.setattr(cli_mod, "HOME_CFG", str(cfg))
    return cfg


@pytest.mark.parametrize(("answers", "error"), [
    ("new-key\n\n", SystemExit),
    ("  \nnew-secret\n", SystemExit),
    ("new-key\n", EOFError),
])
def test_incomplete_setup_preserves_existing_config(existing_config, monkeypatch, answers, error):
    previous = existing_config.read_bytes()
    monkeypatch.setattr("sys.stdin", io.StringIO(answers))
    with pytest.raises(error):
        cli.main(["setup"])
    assert existing_config.read_bytes() == previous


def test_setup_replaces_existing_config_with_complete_input(existing_config, monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO("new-key\nnew-secret\n"))
    cli.main(["setup"])
    assert json.loads(existing_config.read_text(encoding="utf-8")) == {
        "consumer_key": "new-key", "consumer_secret": "new-secret"}


def test_search_json(env):
    code, out, _ = env(["search", "ti=coffee", "--n", "5", "--json"])
    assert code == 0
    data = json.loads(out)
    assert data["total"] == 245
    assert data["count"] == 1
    r0 = data["results"][0]
    assert r0["publicationNumber"] == "EP4741742A1"
    assert r0["title"] == "Ice maker"
    assert r0["applicants"] == ["LG ELECTRONICS INC"]
    assert r0["date"] == "2024-10-02"


def test_search_human(env):
    code, out, _ = env(["search", "ti=coffee", "--n", "5"])
    assert code == 0
    assert "EP4741742A1" in out
    assert "Total hits: 245" in out


def test_citations_json(env):
    code, out, _ = env(["citations", "EP1000000", "--json"])
    data = json.loads(out)
    assert data["total"] == 7
    assert data["citing"] == ["12345678", "23456789"]


def test_claims_json(env):
    code, out, _ = env(["claims", "EP4741742A1", "--json"])
    data = json.loads(out)
    assert data["publicationNumber"] == "EP4741742A1"
    assert "capsule" in data["text"]


def test_family_json(env):
    code, out, _ = env(["family", "EP4741742A1", "--json"])
    data = json.loads(out)
    assert data["members"] == ["EP4741742A1", "WO2026043048A1"]


def test_legal_json(env):
    code, out, _ = env(["legal", "CN115152037", "--json"])
    data = json.loads(out)
    assert data["count"] == 2
    assert data["events"][0]["code"] == "STAA"
    assert "REQUEST FOR EXAMINATION" in data["events"][0]["text"]


def test_usage_json(env):
    code, out, _ = env(["usage", "--json"])
    assert json.loads(out)["usedQuota"] == 42


def test_network_error_exits_1_with_json_error(env, monkeypatch):
    def boom(self, path, *args, **kwargs):
        raise RuntimeError("connection refused")

    monkeypatch.setattr("epo_ops_cli.core.client.OpsClient.request", boom)
    code, out, _ = env(["search", "ti=coffee", "--json"])
    assert code == 1
    data = json.loads(out)
    assert data["error"]["type"] == "RuntimeError"
    assert "hint" in data["error"]


def test_human_error_goes_to_stderr(env, monkeypatch):
    def boom(self, path, *args, **kwargs):
        raise RuntimeError("connection refused")

    monkeypatch.setattr("epo_ops_cli.core.client.OpsClient.request", boom)
    code, out, err = env(["search", "ti=coffee"])
    assert code == 1
    assert out == ""
    assert "Error" in err


def test_usage_error_exits_2(env):
    code, _, err = env(["search"])  # missing required query
    assert code == 2
    assert "usage" in err.lower()
