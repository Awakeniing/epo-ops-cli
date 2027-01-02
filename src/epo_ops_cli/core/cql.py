# -*- coding: utf-8 -*-
"""CQL builder + whitelist of official OPS search fields.

Whitelist source: EPO OPS Reference Guide v1.3.20, sections 4.2/4.4 —
every entry verified against the live service. Invalid fields are rejected
BEFORE a request is sent, so typos never burn quota.
Full annotated catalogue: docs/CQL-FIELDS.md.
"""
import sys

from .client import UnverifiedParameterError

# Official index catalogue (Reference Guide 4.2), calibrated live
FIELDS = {
    "ti": "title", "ab": "abstract (official short form; abs= is NOT valid)",
    "ta": "title + abstract", "in": "inventor", "pa": "applicant",
    "ia": "inventor + applicant combined",
    "pn": "publication number, any format (no docdb dots)",
    "spn": "epodoc publication number (exact)",
    "ap": "epodoc application number", "pr": "epodoc priority",
    "num": "any number format (pub/app/pri)",
    "pd": "publication date (8 forms + within + ranges)",
    "ct": "cited publication = forward citations",
    "famn": "simple family ID (numeric)",
    "cl": "CPC or IPC classification symbol",
    "cpc": "CPC any (supports =/low drill-down)", "cpci": "CPC inventive",
    "ipc": "IPC 1-8", "ic": "IPC 1-8",
    "ci": "IPC8 core inventive", "cn": "IPC8 core additional",
    "ai": "IPC8 advanced inventive", "an": "IPC8 advanced additional",
    "a": "IPC8 advanced any", "c": "IPC8 core any",
    "txt": "full text (multi-word terms MUST be quoted)",
    "cpca": "CPC additional (server occasionally 500s; caller should tolerate/retry)",
}
# Listed in the catalogue but the service keeps returning 500 DomainAccess
RETRYABLE_500 = {"ex": "cited in examination (500 DomainAccess, retry later)",
                 "op": "cited in opposition (same)",
                 "rf": "cited by applicant (same)",
                 "oc": "other citation (same)"}
# Confirmed not searchable (400 InvalidQuery / not a catalogue abbreviation)
BROKEN_FIELDS = {"cpcc": "confirmed CPC + country (404 x2)",
                 "abs": "not the official short form (400, use ab)",
                 "desc": "not a search field (400, full text uses txt=)",
                 "tiabs": "not a search field (400, use ta)",
                 "icat": "not a search field (400)"}
OPERATORS = {"AND", "OR", "NOT", "within", "prox"}
PROX_UNITS = ("word", "sentence", "paragraph", "document")


def _field_check(f):
    base = f.lower()
    if base in RETRYABLE_500:
        sys.stderr.write("[cql] field %r currently returns 500 DomainAccess "
                         "server-side (retryable): %s\n" % (f, RETRYABLE_500[base]))
        return base
    if base in BROKEN_FIELDS:
        raise UnverifiedParameterError(
            "field %r is not searchable (%s)." % (f, BROKEN_FIELDS[base]))
    if base not in FIELDS:
        raise UnverifiedParameterError(
            "field %r is not in the official index catalogue. "
            "Common mistakes: abs= should be ab=; desc= is not searchable "
            "(use txt= with quotes for full text)." % f)
    return base


def term(field, value, exact=True):
    """term('ti', 'ice maker') -> ti="ice maker"; wildcards stay unquoted."""
    _field_check(field)
    v = '"%s"' % value if (" " in value or exact) and not any(ch in value for ch in "*?#") else value
    return "%s=%s" % (field.lower(), v)


def within_date(field, year_or_range):
    """within_date('pd', '2020') -> pd within "2020" """
    _field_check(field)
    return "%s within \"%s\"" % (field.lower(), year_or_range)


def proximity(field_a, val_a, field_b, val_b, distance=3, unit=None):
    """Official proximity operator: prox/distance<=N or prox/unit=sentence."""
    prox = "prox/unit=%s" % unit if unit else "prox/distance<=%d" % distance
    return "%s %s %s=%s" % (term(field_a, val_a), prox, field_b.lower(), val_b)


def build(*parts):
    """AND-join sub-expressions; pass nested groups as explicit '( ... )' strings."""
    return " AND ".join(parts)


def validate(expr):
    """Validate a whole expression: rejects unknown fields and NEAR before sending."""
    import re
    # Ignore field-like text and operator words inside quoted search terms.
    # An escaped quote belongs to its term. Keep separators between tokens.
    syntax = re.sub(r'"(?:[^"\\]|\\.)*"', ' ', expr)
    if '"' in syntax:
        raise UnverifiedParameterError("unterminated quoted search term")
    for m in re.finditer(r"(?<![\w/])([a-zA-Z]+)\s*=", syntax):
        _field_check(m.group(1))
    if re.search(r"\bNEAR\b", syntax, re.I):
        raise UnverifiedParameterError(
            "NEAR is not an official operator; use prox/distance<=N (guide 4.4.5)")
    return expr
