import epo_ops_cli.services.docs as docs_mod
from conftest import FakeResponse
from epo_ops_cli.services.docs import DocsService
from epo_ops_cli.services.search import SearchService

SEARCH_XML = """<?xml version="1.0" encoding="UTF-8"?>
<ops:exchange-documents xmlns:ops="http://www.epo.org/ops" total-result-count="245">
  <exchange-document country="EP" doc-number="4741742" kind="A1">
    <bibliographic-data>
      <invention-title lang="en">Ice maker</invention-title>
      <parties><applicants><applicant><applicant-name><name>LG ELECTRONICS INC</name></applicant-name></applicant></applicants></parties>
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

NESTED_ABSTRACT_XML = """<?xml version="1.0" encoding="UTF-8"?>
<ops:ops-document xmlns:ops="http://www.epo.org/ops">
  <exchange-document country="EP" doc-number="4066284" kind="A1">
    <bibliographic-data>
      <abstract lang="en"><p>Nested abstract text.</p></abstract>
    </bibliographic-data>
  </exchange-document>
</ops:ops-document>
"""


class StaticClient:
    """OpsClient stand-in returning canned XML per path fragment."""

    def __init__(self, routes):
        self.routes = routes
        self.calls = []

    def request(self, path, data=None, headers=None, timeout=90):
        self.calls.append((path, data, headers))
        for key, resp in self.routes.items():
            if key in path:
                return FakeResponse(text=resp)
        return FakeResponse(text="", status_code=404)


def test_search_total_and_constituents():
    c = StaticClient({"/published-data/search": SEARCH_XML})
    r = SearchService(c).search_with_abstracts("ti=coffee", 100)
    assert r["total"] == 245
    path, _, headers = c.calls[0]
    assert "/abstract,biblio" in path
    assert headers["X-OPS-Range"] == "1-100"


def test_search_refs_only_numeric():
    c = StaticClient({"/published-data/search": CITED_XML})
    r = SearchService(c).search("ct=EP1000000")
    assert r["refs"] == ["12345678", "23456789"]


def test_fulltext_guard_skips_non_epwo_without_request():
    c = StaticClient({})
    r = DocsService(c).get("CN115152037", "claims")
    assert "skipped" in r
    assert c.calls == []  # guard fires before any request


def test_get_claims_returns_xml():
    c = StaticClient({"/claims": CLAIMS_XML})
    r = DocsService(c).get("EP4741742A1", "claims")
    assert "skipped" not in r and "error" not in r
    assert "/claims" in c.calls[0][0]


def test_abstracts_batches_and_sleeps(monkeypatch):
    sleeps = []
    monkeypatch.setattr(docs_mod.time, "sleep", lambda s: sleeps.append(s))
    c = StaticClient({"/abstract": ABSTRACT_XML})
    res = DocsService(c).abstracts(["EP1000000A1"] * 15)
    assert len(c.calls) == 2          # 15 numbers -> batches of 10 + 5
    assert sleeps == [1.0, 1.0]       # one pause after each batch
    assert res == {"EP1000000A1": "A capsule for beverages."}


def test_abstracts_finds_nested_abstract(monkeypatch):
    monkeypatch.setattr(docs_mod.time, "sleep", lambda s: None)
    c = StaticClient({"/abstract": NESTED_ABSTRACT_XML})
    res = DocsService(c).abstracts(["EP4066284A1"])
    assert res == {"EP4066284A1": "Nested abstract text."}


def test_document_summary_reports_nested_abstract():
    c = StaticClient({"/biblio": NESTED_ABSTRACT_XML})
    result = DocsService(c).get("EP4066284A1", "biblio")
    assert result["docs"] == [{"pn": "EP4066284A1", "has_abstract": True}]


def test_ignore_other_abstract_tags(monkeypatch):
    xml = CLAIMS_XML.replace("<claims>", "<non-abstract>Unrelated</non-abstract><claims>")
    assert DocsService._docs(xml) == [{"pn": "EP4741742A1", "has_abstract": False}]
    monkeypatch.setattr(docs_mod.time, "sleep", lambda s: None)
    c = StaticClient({"/abstract": xml})
    assert DocsService(c).abstracts(["EP4741742A1"]) == {"EP4741742A1": ""}


def test_namespaced_abstract_without_children():
    xml = ABSTRACT_XML.replace('<abstract lang="en"><p>A capsule for beverages.</p></abstract>',
                               '<ops:abstract>Text only</ops:abstract>')
    assert DocsService._docs(xml)[0]["has_abstract"] is True
