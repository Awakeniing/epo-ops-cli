# -*- coding: utf-8 -*-
"""CPC classification service: browse the tree, map keywords to classes,
convert between classification schemes."""
import re
import xml.etree.ElementTree as ET


class ClassificationService:
    def __init__(self, client):
        self.c = client

    def schema(self, symbol, depth=None, ancestors=False, navigation=False):
        """Browse a CPC classification tree."""
        q = []
        if depth is not None:
            q.append("depth=%s" % depth)
        if ancestors:
            q.append("ancestors=true")
        if navigation:
            q.append("navigation=true")
        path = "/classification/cpc/" + symbol + ("?" + "&".join(q) if q else "")
        r = self.c.request(path)
        symbols = [t.text for t in ET.fromstring(r.text).iter()
                   if t.tag.endswith("classification-symbol") and t.text]
        return {"status": r.status_code, "symbols": symbols,
                "n_items": r.text.count("classification-item")}

    def keyword_search(self, keyword, rng="1-10"):
        """Map a technical keyword to CPC symbols (sorted by relevance share)."""
        import urllib.parse
        r = self.c.request("/classification/cpc/search/?q=%s&Range=%s"
                           % (urllib.parse.quote(keyword), rng))
        if r.status_code != 200:
            return {"status": r.status_code, "results": []}
        hits = []
        for el in ET.fromstring(r.text).iter():
            if el.tag.endswith("classification-statistics"):
                title = ""
                for t in el.iter():
                    if t.tag.endswith("text") and t.text and t.text.strip():
                        title = t.text.strip()
                        break
                hits.append({"symbol": el.get("classification-symbol", ""),
                             "pct": float(el.get("percentage") or 0), "title": title})
        hits.sort(key=lambda x: -x["pct"])
        return {"status": r.status_code, "results": hits}

    def map(self, symbol, src="ecla", dst="cpc"):
        """Convert between classification schemes (default ECLA -> CPC)."""
        r = self.c.request("/classification/map/%s/%s/%s" % (src, symbol, dst))
        return {"status": r.status_code,
                "symbols": re.findall(r'<classification-symbol>([^<]+)</classification-symbol>', r.text)}

    def media(self, media_name):
        """Fetch a CPC media file (name comes from the schema response)."""
        r = self.c.request("/classification/cpc/media/%s" % media_name)
        return {"status": r.status_code, "bytes": len(r.content),
                "is_gif": r.content[:4] == b"GIF8"}
