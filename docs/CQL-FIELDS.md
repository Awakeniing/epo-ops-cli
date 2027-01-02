# CQL field catalogue (live-verified)

The whitelist in `src/epo_ops_cli/core/cql.py` comes from the EPO OPS
Reference Guide v1.3.20 (§4.2 index catalogue, §4.4 operators) — and every
entry below has been exercised against the live service. This page records
what actually works, which is not always what the catalogue claims.

Local validation treats double-quoted text as a search term. For example,
`ti="near field communication"` keeps the word `near` in the title, while
`ti=coil NEAR pa=acme` still reports an unsupported operator. Close every
quoted term before adding another field.

## Searchable fields

| Field | Meaning | Notes |
|-------|---------|-------|
| `ti` | Title | CJK titles go through `txt=`, not `ti=` |
| `ab` | Abstract | official short form; **`abs=` is invalid** (400) |
| `ta` | Title + abstract | |
| `in` | Inventor | |
| `pa` | Applicant | |
| `ia` | Inventor + applicant combined | handy when roles are unclear |
| `pn` | Publication number, any format | dotted docdb form not accepted |
| `spn` | epodoc publication number | exact |
| `ap` | epodoc application number | |
| `pr` | epodoc priority | |
| `num` | Any number (pub/app/pri) | |
| `pd` | Publication date | 8 date forms, `within "2020"`, `within "2020,2022"` ranges |
| `ct` | Cited publication | the forward-citation trick: `ct=EP1000000` finds citing docs |
| `famn` | Simple family ID | numeric family number |
| `cl` | CPC or IPC symbol | |
| `cpc` | CPC, any level | supports `=` and `/low` drill-down |
| `cpci` | CPC inventive | |
| `ipc` / `ic` | IPC 1–8 | |
| `ci` | IPC8 core, inventive | |
| `cn` | IPC8 core, additional | |
| `ai` | IPC8 advanced, inventive | |
| `an` | IPC8 advanced, additional | |
| `a` | IPC8 advanced, any | |
| `c` | IPC8 core, any | |
| `txt` | Full text | multi-word terms **must** be quoted; single words fine bare |
| `cpca` | CPC additional | server occasionally 500s — retry later |

## Listed in the catalogue but currently broken (500 DomainAccess)

These respond `500 SERVER.DomainAccess` consistently at verification time.
The whitelist lets them through with a warning since they may recover; wrap
calls in retry tolerance:

| Field | Meaning |
|-------|---------|
| `ex` | Cited during examination |
| `op` | Cited during opposition |
| `rf` | Cited by applicant |
| `oc` | Other citation |

## Confirmed not searchable (rejected before sending)

| Field | Reality |
|-------|---------|
| `cpcc` | confirmed-CPC + country → 404 |
| `abs` | not the official abbreviation (400) — use `ab` |
| `desc` | not a search field (400) — full text uses `txt=` with quotes |
| `tiabs` | not a search field (400) — use `ta` |
| `icat` | not a search field (400) |

## Operators

`AND` · `OR` · `NOT` · `within` (dates) · `prox`

Proximity: `A prox/distance<=3 B` (words apart) or `A prox/unit=sentence B`.
Units: `word`, `sentence`, `paragraph`, `document`.

**`NEAR` is not an official operator** — other databases accept it, OPS does
not. The whitelist rejects it and points to `prox`.

## Patterns that come up constantly

```
ti="ice maker" AND pa="lg electronics"       # applicant + subject
ti=spher* AND pa=lg                          # wildcard catch-all (spheres, sphères...)
ti=ice AND pa=lg AND pd within "2000"        # year probing: walk backwards to the earliest
txt="ice expansion" AND pa=lg                # phrase in full text
ct=EP1000000                                 # who cites this document
```

Wildcard terms must not be quoted; quoted phrases must not contain wildcards.

## Contributing calibration data

Verified something new (a field recovered, a new failure mode, another 500)?
Open an issue with the exact request and response, then PR the change into
`core/cql.py` and this file. Live evidence required — that is what keeps this
table trustworthy.
