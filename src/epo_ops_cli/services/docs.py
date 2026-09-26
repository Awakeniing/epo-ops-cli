# -*- coding: utf-8 -*-
"""Document service (biblio/abstract/claims/description).

Coverage-aware: full-text kinds exist only for EP/WO documents — callers get
a friendly `skipped` note instead of a 404. Bulk abstracts are batched with
a pause between batches to stay fair-use friendly.
"""
import time
import xml.etree.ElementTree as ET
from ..core.numbers import strip_kind, bulk_body

EP_WO_ONLY = ("claims", "description", "fulltext")


class DocsService:
    def __init__(self, client):
        self.c = client

    @staticmethod
    def _docs(xml_text):
        out = []
        for e in ET.fromstring(xml_text).iter():
            if e.tag.endswith("exchange-document"):
                out.append({"pn": (e.get("country", "") + e.get("doc-number", "") + e.get("kind", "")),
                            "has_abstract": any(c.tag.endswith("abstract") for c in e)})
        return out

    @staticmethod
    def _fulltext_inquiry(xml_text):
        """Parse a fulltext inquiry (ops:fulltext-instance): [{part, lang, pages}].

        Note: the inquiry carries no image links; those come from the
        images inquiry.
        """
        out = []
        for el in ET.fromstring(xml_text).iter():
            if el.tag.endswith("fulltext-instance"):
                out.append({"part": el.get("desc", ""), "lang": el.get("lang", ""),
                            "pages": int(el.get("number-of-pages") or 0)})
        return out

    def fulltext_inquiry(self, pn):
        """Query which full-text parts (claims/description) exist, language and pages."""
        r = self.c.request("/published-data/publication/epodoc/%s/fulltext" % strip_kind(pn))
        if r.status_code != 200:
            return {"pn": pn, "error": "HTTP%d" % r.status_code}
        parts = self._fulltext_inquiry(r.text)
        # number-of-pages only appears on page-bearing variants; 0 when absent
        return {"pn": pn, "parts": parts,
                "note": "image links come from the images inquiry"} if parts else {"pn": pn, "parts": []}

    def get(self, pn, endpoint="biblio"):
        """Single document. endpoint: biblio/abstract/claims/description/fulltext/equivalents."""
        if pn[:2] not in ("EP", "WO") and endpoint in EP_WO_ONLY:
            return {"pn": pn, "skipped": "%s is only available for EP/WO documents" % endpoint}
        r = self.c.request("/published-data/publication/epodoc/%s" % endpoint,
                           data="(%s)" % strip_kind(pn))
        if r.status_code != 200:
            return {"pn": pn, "error": "HTTP%d" % r.status_code}
        return {"pn": pn, "xml": r.text, "docs": self._docs(r.text)}

    def abstracts(self, pns, batch=10):
        """Bulk-fetch abstracts in batches (default 10) with a 1s pause between
        batches. Returns {pn: abstract_text}."""
        res = {}
        for i in range(0, len(pns), batch):
            chunk = pns[i:i + batch]
            r = self.c.request("/published-data/publication/epodoc/abstract",
                               data=bulk_body(chunk))
            if r.status_code != 200:
                continue
            for e in ET.fromstring(r.text).iter():
                if e.tag.endswith("exchange-document"):
                    pn = e.get("country", "") + e.get("doc-number", "") + e.get("kind", "")
                    # abstract may sit directly under exchange-document or
                    # nested inside bibliographic-data depending on the variant
                    ab = next((c for c in e.iter() if c.tag.endswith("abstract")), None)
                    res[pn] = "".join(ab.itertext()).strip() if ab is not None else ""
            time.sleep(1.0)
        return res

    def fulltext(self, pn):
        """Coverage-aware full text: non-EP/WO gets a skip note, not a 404."""
        return self.get(pn, "fulltext")
