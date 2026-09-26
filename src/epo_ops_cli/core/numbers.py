# -*- coding: utf-8 -*-
"""Publication number formats: strip kind codes, dotted form, bulk bodies."""
import re


def strip_kind(pn):
    """EP4812009A1 -> EP4812009; CN122294971A -> CN122294971; tolerant of dots/case."""
    m = re.match(r"^([A-Z]{2}\d+)", pn.strip().upper().replace(".", ""))
    return m.group(1) if m else pn.strip().upper()


def dotted(pn):
    """EP1000000A1 -> EP.1000000.A1 (docdb GET path form)."""
    m = re.match(r"^([A-Z]{2})(\d+)([A-Z]\d*)$", pn.strip().upper())
    return "%s.%s.%s" % m.groups() if m else pn.upper()


def bulk_body(pns):
    """Bulk POST body: one kind-stripped number per line, parenthesised."""
    return "\n".join("(%s)" % strip_kind(p) for p in pns)


# Per-country kind-code rules (extension point): CN 1-char kinds, US 2-char
# pre-grant codes, JP renumbered by era.
COUNTRY_RULES = {"CN": "kind is 1 char (A/B/U/Y/Z); application no. 9 digits (post-2003)",
                 "US": "pre-grant A1/A2/B1; plant P*; reissue E*",
                 "JP": "pre-2000: 2-digit era + 6 digits; after: 4-digit era + 6 digits",
                 "KR": "10/12/14-digit transitions over the years"}
