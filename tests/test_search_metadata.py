"""Offline search metadata tests with multiple candidate elements."""

from epo_ops_cli.cli import _parse_search_docs


def test_prefer_english_title_and_preserve_inline_text():
    xml = """
    <exchange-document>
      <invention-title lang="de">Wasser</invention-title>
      <invention-title lang="en">H<sub>2</sub>O treatment</invention-title>
    </exchange-document>"""
    assert _parse_search_docs(xml)[0]["title"] == "H2O treatment"


def test_prefer_english_title_without_child_elements():
    xml = """
    <exchange-document>
      <invention-title lang="fr">Eau</invention-title>
      <invention-title lang="en">Water</invention-title>
    </exchange-document>"""
    assert _parse_search_docs(xml)[0]["title"] == "Water"


def test_only_use_publication_dates():
    xml = """
    <results xmlns="urn:example">
      <exchange-document>
        <application-reference><document-id><date>20200101</date></document-id></application-reference>
        <publication-reference><document-id><date>20220101</date></document-id></publication-reference>
      </exchange-document>
      <exchange-document>
        <priority-claim><date>20190101</date></priority-claim>
      </exchange-document>
    </results>"""
    assert [doc["date"] for doc in _parse_search_docs(xml)] == ["20220101", ""]


def test_empty_translation_keeps_first_nonempty_title():
    xml = """
    <exchange-document date="20240201">
      <invention-title lang="fr">Eau</invention-title>
      <invention-title lang="en">  </invention-title>
      <invention-title lang="de">Wasser</invention-title>
    </exchange-document>"""
    doc = _parse_search_docs(xml)[0]
    assert doc["title"] == "Eau"
    assert doc["date"] == "20240201"
