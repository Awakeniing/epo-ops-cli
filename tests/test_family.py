"""Family member numbers must come from a single publication identifier."""

from epo_ops_cli.cli import _parse_family


def test_ignore_application_and_priority_identifiers():
    xml = """
    <ops:family xmlns:ops="http://www.epo.org/ops">
      <ops:family-member>
        <application-reference><document-id>
          <country>DE</country><doc-number>111</doc-number>
        </document-id></application-reference>
        <ops:publication-reference><document-id>
          <country>EP</country><doc-number>222</doc-number><kind>A1</kind>
        </document-id></ops:publication-reference>
      </ops:family-member>
      <ops:family-member>
        <priority-claim><document-id><doc-number>333</doc-number></document-id></priority-claim>
      </ops:family-member>
    </ops:family>"""
    assert _parse_family(xml) == ["EP222A1"]


def test_keep_identifiers_separate_and_deduplicate_in_order():
    xml = """
    <family>
      <family-member>
        <publication-reference>
          <document-id><country>US</country></document-id>
          <document-id><doc-number> WO123 </doc-number></document-id>
        </publication-reference>
      </family-member>
      <family-member>
        <publication-reference><document-id>
          <country>EP</country><doc-number>456</doc-number>
        </document-id></publication-reference>
        <application-reference><document-id><kind>A</kind></document-id></application-reference>
      </family-member>
      <family-member>
        <publication-reference><document-id><doc-number>WO123</doc-number></document-id></publication-reference>
      </family-member>
    </family>"""
    assert _parse_family(xml) == ["WO123", "EP456"]
