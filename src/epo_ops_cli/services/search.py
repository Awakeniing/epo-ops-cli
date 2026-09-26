# -*- coding: utf-8 -*-
"""Search service: hit totals, citation lists, bulk-with-abstracts in one request."""
import xml.etree.ElementTree as ET


class SearchService:
    def __init__(self, client):
        self.c = client

    @staticmethod
    def _total(xml_text):
        for el in ET.fromstring(xml_text).iter():
            if el.get("total-result-count"):
                return int(el.get("total-result-count"))
        return None

    def search(self, cql_expr, n=25, constituents=None):
        """Run a CQL search. constituents=['abstract','biblio'] inlines them."""
        import urllib.parse
        seg = ("/" + ",".join(constituents)) if constituents else ""
        r = self.c.request("/published-data/search%s?q=%s" % (seg, urllib.parse.quote(cql_expr)),
                           headers={"X-OPS-Range": "1-%d" % min(n, 100)})
        if r.status_code != 200:
            raise RuntimeError("HTTP%d: %s" % (r.status_code, r.text[:200]))
        return {"total": self._total(r.text), "xml": r.text,
                "refs": [t.text for t in ET.fromstring(r.text).iter()
                         if t.tag.endswith("doc-number") and t.text and t.text[0].isdigit()][:n]}

    def search_with_abstracts(self, cql_expr, n=100):
        """Up to 100 results with abstracts in a single request."""
        return self.search(cql_expr, n, constituents=["abstract", "biblio"])
