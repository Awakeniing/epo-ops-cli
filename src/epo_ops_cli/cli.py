# -*- coding: utf-8 -*-
"""epo — command-line client for the EPO OPS 3.2 API.

Patent search for humans and AI agents: search, citations, abstracts,
claims, description, family, legal events and quota usage — with built-in
guardrails (CQL field whitelist, coverage awareness) and optional
machine-readable JSON output on every command.

Usage:
  epo setup                                     first-time credential setup
  epo search "ti=(ice maker) AND pa=lg" --n 5 [--json]
  epo citations CN115152037 [--json]            who cites this patent
  epo abstracts CN115152037 EP4066284A1 [--json]
  epo claims EP4066284A1 [--json]               EP/WO only
  epo description EP4066284A1 [--json]          EP/WO only
  epo family CN115152037 [--json]
  epo legal CN115152037 [--json]
  epo usage [--json]                            today's quota consumption

Credentials live in ~/.epo/ops_config.json and never leave this machine
except to the EPO authentication endpoint. Exit codes and JSON field names
are a frozen contract: see docs/OUTPUT-CONTRACT.md.
"""
import argparse
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

from . import __version__

HOME_DIR = os.path.join(os.path.expanduser("~"), ".epo")
HOME_CFG = os.path.join(HOME_DIR, "ops_config.json")


def ensure_config():
    """Return a usable config path; interactively create one if missing."""
    if os.path.exists(HOME_CFG):
        return HOME_CFG
    print("=" * 56)
    print("First run: configure your EPO OPS credentials (once only)")
    print("Get them from developers.epo.org -> My Apps:")
    print("  Consumer Key and Consumer Secret")
    print("=" * 56)
    key = input("Paste Consumer Key: ").strip()
    secret = input("Paste Consumer Secret: ").strip()
    if not key or not secret:
        sys.exit("Both values are required. Rerun: epo setup")
    os.makedirs(HOME_DIR, exist_ok=True)
    with open(HOME_CFG, "w", encoding="utf-8") as f:
        json.dump({"consumer_key": key, "consumer_secret": secret}, f)
    print("Saved to %s\n" % HOME_CFG)
    return HOME_CFG


def re_txt(xml, limit=4000):
    """Strip XML tags and squeeze whitespace; truncate to `limit` chars."""
    t = re.sub(r"<[^>]+>", " ", xml)
    return re.sub(r"\s+", " ", t).strip()[:limit]


def _pn(e):
    """Assemble a publication number from an exchange-document element."""
    return e.get("country", "") + e.get("doc-number", "") + e.get("kind", "")


def _parse_search_docs(xml_text):
    """Extract result dicts from a search response with abstract+biblio."""
    out = []
    for e in ET.fromstring(xml_text).iter():
        if not e.tag.endswith("exchange-document"):
            continue
        title = ""
        for el in e.iterfind(".//{*}invention-title"):
            text = " ".join("".join(el.itertext()).split())
            if text and el.get("lang") == "en":
                title = text
                break
            if not title:
                title = text
        abs_el = next((c for c in e if c.tag.endswith("abstract")), None)
        applicants = []
        seen = set()
        for el in e.iter():
            if el.tag.endswith("applicants"):
                for n in el.iter():
                    if n.tag.endswith("name") and n.text and n.text.strip():
                        name = " ".join(n.text.split())
                        if name not in seen:
                            seen.add(name)
                            applicants.append(name)
                break
        date = e.get("date") or ""
        if not date:
            # publication date lives in publication-reference/document-id/date
            path = ".//{*}publication-reference/{*}document-id/{*}date"
            for el in e.iterfind(path):
                if el.text and el.text.strip():
                    date = el.text.strip()
                    break
        out.append({
            "publicationNumber": _pn(e),
            "title": title[:500],
            "abstract": re_txt("".join(abs_el.itertext()), 800) if abs_el is not None else "",
            "applicants": applicants,
            "date": date,
        })
    return out


def _parse_family(xml_text):
    """Extract family member publication numbers."""
    members = []
    for fm in ET.fromstring(xml_text).iter():
        if not fm.tag.endswith("family-member"):
            continue
        country = num = kind = ""
        for el in fm.iter():
            if el.tag.endswith("country") and el.text and not country:
                country = el.text
            elif el.tag.endswith("doc-number") and el.text and not num:
                num = el.text
            elif el.tag.endswith("kind") and el.text and not kind:
                kind = el.text
        pn = country + num + kind
        if pn and pn not in members:
            members.append(pn)
    return members


def _parse_legal(xml_text):
    """Extract legal events as {code, desc, text} dicts.

    The legal POST endpoint returns <legal code=... desc=...> elements with
    raw <pre> text lines inside a patent-family wrapper.
    """
    events = []
    for el in ET.fromstring(xml_text).iter():
        if el.tag.endswith("legal"):
            pre = " ".join(p.text.strip() for p in el
                           if p.tag.endswith("pre") and p.text and p.text.strip())
            events.append({
                "code": el.get("code", ""),
                "desc": el.get("desc", ""),
                "text": re_txt(pre, 300),
            })
    return events


def _emit(payload, as_json, human_fn):
    if as_json:
        print(json.dumps(payload, ensure_ascii=False))
    else:
        human_fn()


def main(argv=None):
    if sys.platform == "win32":
        try:
            # Interactive consoles use the Windows Unicode API (correct CJK);
            # switch to UTF-8 only when output is redirected to a file/pipe.
            if not sys.stdout.isatty():
                sys.stdout.reconfigure(encoding="utf-8", errors="replace")
                sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    ap = argparse.ArgumentParser(
        prog="epo", description="Command-line client for the EPO OPS 3.2 API")
    ap.add_argument("--version", action="version",
                    version="%(prog)s " + __version__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("setup", help="store Consumer Key / Secret (first run)")
    p = sub.add_parser("search", help="search patents (titles + abstracts)")
    p.add_argument("query")
    p.add_argument("--n", type=int, default=10)
    p.add_argument("--json", action="store_true", help="machine-readable output")
    for name, help_ in (("citations", "who cites this patent (forward citations)"),
                        ("claims", "claims (EP/WO only)"),
                        ("description", "description text (EP/WO only)"),
                        ("family", "simple patent family"),
                        ("legal", "legal events")):
        p = sub.add_parser(name, help=help_)
        p.add_argument("pn")
        p.add_argument("--json", action="store_true", help="machine-readable output")
    p = sub.add_parser("abstracts", help="batch-fetch abstracts (up to 20)")
    p.add_argument("pns", nargs="+")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    p = sub.add_parser("usage", help="today's quota consumption")
    p.add_argument("--json", action="store_true", help="machine-readable output")

    a = ap.parse_args(argv)

    if a.cmd == "setup":
        if os.path.exists(HOME_CFG):
            os.remove(HOME_CFG)
            print("Cleared previous credentials, please re-enter:")
        ensure_config()
        print('Done. Verify with: epo search "txt=coffee" --n 5')
        return

    from .core import cql
    from .core.client import OpsClient
    from .core.numbers import strip_kind
    from .services.docs import DocsService
    from .services.search import SearchService

    client = OpsClient(cfg_path=ensure_config())
    search, docs = SearchService(client), DocsService(client)

    try:
        if a.cmd == "search":
            r = search.search(cql.validate(a.query), a.n,
                              constituents=["abstract", "biblio"])
            results = _parse_search_docs(r["xml"])
            _emit(
                {"query": a.query, "total": r["total"],
                 "count": len(results), "results": results},
                a.json,
                lambda: (
                    print("Total hits: %s, returned: %d\n" % (r["total"], len(results))),
                    [print("%s | %s\n   %s\n" % (d["publicationNumber"], d["title"], d["abstract"]))
                     for d in results],
                ),
            )

        elif a.cmd == "citations":
            r = search.search("ct=%s" % strip_kind(a.pn), 25)
            refs = r["refs"][:15]
            _emit(
                {"publicationNumber": a.pn, "total": r["total"],
                 "count": len(refs), "citing": refs},
                a.json,
                lambda: (
                    print("Documents citing %s: total %s" % (a.pn, r["total"])),
                    print("Sample: %s" % ", ".join(refs)),
                ),
            )

        elif a.cmd == "abstracts":
            m = docs.abstracts(a.pns[:20])
            items = [{"publicationNumber": k, "abstract": v[:600]} for k, v in m.items()]
            _emit(
                {"count": len(items), "abstracts": items},
                a.json,
                lambda: [print("%s\n%s\n" % (k, v[:600])) for k, v in m.items()],
            )

        elif a.cmd in ("claims", "description"):
            r = docs.get(a.pn, a.cmd)
            if "skipped" in r:
                note = ("%s is only available for EP/WO documents" % a.cmd)
                _emit({"publicationNumber": a.pn, "skipped": note}, a.json,
                      lambda: print(note))
            elif "error" in r:
                msg = ("HTTP %s (404 = this document has no %s data; "
                       "EP/WO only)" % (r["error"], a.cmd))
                _emit_error(a, msg)
            else:
                text = re_txt(r["xml"], 6000)
                _emit({"publicationNumber": a.pn, "text": text}, a.json,
                      lambda: print("%s %s:\n%s" % (a.pn, a.cmd, text)))

        elif a.cmd == "family":
            r = client.request("/family/publication/epodoc/%s" % strip_kind(a.pn))
            members = _parse_family(r.text) if r.status_code == 200 else []
            _emit(
                {"publicationNumber": a.pn, "status": r.status_code,
                 "count": len(members), "members": members},
                a.json,
                lambda: print("HTTP%d family:\n%s" % (
                    r.status_code,
                    ", ".join(members) if members else
                    re_txt(r.text, 6000) if r.status_code == 200 else
                    "(404 = family data for freshly published documents may lag)",
                )),
            )

        elif a.cmd == "legal":
            r = client.request("/legal/publication/epodoc",
                               data="(%s)" % strip_kind(a.pn))
            events = _parse_legal(r.text) if r.status_code == 200 else []
            _emit(
                {"publicationNumber": a.pn, "status": r.status_code,
                 "count": len(events), "events": events},
                a.json,
                lambda: print("HTTP%d legal events:\n%s" % (
                    r.status_code,
                    "\n".join("- [%s] %s: %s" % (e["code"], e["desc"], e["text"])
                              for e in events if e["text"] or e["code"]) if events else
                    re_txt(r.text, 6000) if r.status_code == 200 else "(no data)",
                )),
            )

        elif a.cmd == "usage":
            u = client.usage()
            _emit(u, a.json, lambda: print(json.dumps(u, ensure_ascii=False)[:2000]))

    except Exception as e:
        hint = ("Common causes: 401 = wrong credentials (rerun: epo setup); "
                "network error = check proxy / campus network.")
        if getattr(a, "json", False):
            print(json.dumps({"error": {"type": type(e).__name__,
                                        "message": str(e)[:300],
                                        "hint": hint}}, ensure_ascii=False))
        else:
            print("Error: %s %s" % (type(e).__name__, str(e)[:300]), file=sys.stderr)
            print(hint, file=sys.stderr)
        sys.exit(1)


def _emit_error(a, msg):
    """A defined business error: report it and exit 1 (frozen contract)."""
    if getattr(a, "json", False):
        print(json.dumps({"publicationNumber": a.pn, "error": msg},
                         ensure_ascii=False))
    else:
        print("%s: %s" % (a.pn, msg), file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    main()
