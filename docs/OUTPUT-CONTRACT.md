# Output contract (frozen)

Agents and scripts depend on this contract. Within the 0.x and 1.x series:

- **Exit codes** never change meaning;
- **JSON field names** are only ever **added**, never renamed or removed;
- **stdout** carries data (or the JSON document); **stderr** carries
  diagnostics only (human mode).

## Exit codes

| Code | Meaning |
|------|---------|
| 0 | Success (including `skipped` outcomes, e.g. claims requested for a CN document) |
| 1 | Business error — human mode prints to stderr; `--json` mode prints an `error` object to stdout |
| 2 | Usage error — bad command line (argparse) |

## JSON error object (exit 1)

```json
{"error": {"type": "RuntimeError", "message": "HTTP401: ...", "hint": "Common causes: 401 = wrong credentials (rerun: epo setup); ..."}}
```

`claims`/`description` on a document that has no such data return exit 1 with
`{"publicationNumber": "...", "error": "HTTP 404 (404 = ...)"}`.

## Command schemas

Field names below are frozen. New fields may appear at any level — ignore
unknown fields when parsing.

**search** `epo search "<CQL>" --n 10 --json`

```json
{
  "query": "ti=ice",
  "total": 943,
  "count": 10,
  "results": [
    {"publicationNumber": "EP4741742A1",
     "title": "Ice maker",
     "abstract": "An ice maker...",
     "applicants": ["LG ELECTRONICS INC"],
     "date": "2024-10-02"}
  ]
}
```

`total` is the server-side hit count; `count` is the number of returned
entries; `date` is the publication date when the server supplies one (may be
empty).

**citations** `epo citations <PN> --json`

```json
{"publicationNumber": "CN115152037", "total": 35, "count": 15,
 "citing": ["US2020158394A1", "..."]}
```

`citing` holds up to 15 sample citing publications.

**abstracts** `epo abstracts <PN>... --json`

```json
{"count": 2, "abstracts": [{"publicationNumber": "EP4066284A1", "abstract": "..."}]}
```

At most 20 numbers per call; numbers the server could not resolve are absent.
Some documents have no abstract in the bulk response at all — they appear with
an empty `abstract` string.

**claims / description** `epo claims <PN> --json`

```json
{"publicationNumber": "EP4066284A1", "text": "1. A capsule ..."}
```

`text` is plain text cleaned from the XML. Non-EP/WO documents return
`{"publicationNumber": "...", "skipped": "..."}` with exit 0.

**family** `epo family <PN> --json`

```json
{"publicationNumber": "CN115152037", "status": 200, "count": 2,
 "members": ["EP4741742A1", "WO2026043048A1"]}
```

Each member contributes its first publication identifier with a non-empty
document number. Application and priority references are ignored. Repeated
publication numbers appear once, in response order.

**legal** `epo legal <PN> --json`

```json
{"publicationNumber": "CN115152037", "status": 200, "count": 2,
 "events": [
   {"code": "PUAI", "desc": "PUBLIC REFERENCE MADE UNDER ARTICLE 153(3) EPC",
    "text": "ORIGINAL CODE: 0009012 ..."}
 ]}
```

`events` carries `code`/`desc`/`text` per event. Documents without legal data
return `"status": 404` with `"count": 0` and exit 0.

## Known service quirks (not bugs — do not "fix" blindly)

- The OPS service occasionally returns a transient `SERVER.EntityNotFound`
  (HTTP 404) or a 200 with empty content for a document you know has data.
  The tool never retries automatically; wait a moment and run the command
  again before concluding there is no data.
- Kind codes must be stripped for `family`/`legal`/`citations` — the CLI does
  this for you (`EP4066284A1` is sent as `EP4066284`).

**usage** `epo usage --json`

Passthrough of the official EPO usage document (fields are EPO's own); on a
non-200 response: `{"error": <status code>}`.

## Versioning

Contract-affecting changes are breaking changes and bump the major version
(after 1.0) or are limited to additive changes now. Check `epo --version`.
