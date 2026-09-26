# Roadmap

Working notes on where this project is heading. Anything here is claimable —
open an issue to say you're taking it, or propose something not on the list.
Items marked ⭐ are good first issues.

## Near term

- ⭐ **CSV / NDJSON output**: `-f csv -o hits.csv` style export for `search`
  (mirrors the sibling project's format flags).
- ⭐ **`--jq` field projection**: `epo search '...' --json --jq '.results[].publicationNumber'`
  using a small built-in jq subset (no new dependencies).
- ⭐ **Error codes**: structured `E401` / `E400` / `E403` / `ENET` codes in the
  JSON error object (field add — contract-compatible).
- **IPC field verification**: `ipc/ci/cn/ai/an/a/c` entries in the whitelist
  are calibrated but sparsely exercised — live-verify each and extend
  docs/CQL-FIELDS.md with examples.

## Mid term

- **Local response cache** (opt-in, TTL-based) for repeat reads of the same
  document — quota is the scarcest resource.
- **Concurrent batch mode**: fetch families/legal for a list of numbers with
  bounded parallelism and automatic throttling backoff.
- **Proxy documentation & diagnostics**: first-class corporate-proxy support
  notes and an `epo doctor` command.
- **`epo classify` command**: surface `services/classification.py`
  (keyword → CPC symbol mapping) as a CLI command.

## Big bets

- **MCP server mode** (`epo mcp`): expose the CLI's capabilities over the
  Model Context Protocol so agents can call patent search as tools natively.
  This is the most significant differentiation opportunity.
- ~~**PyPI release automation**~~ **done (v0.1.0 is live)**:
  `.github/workflows/release.yml` publishes via Trusted Publishing
  (`workflow_dispatch`, OIDC — no API token). Future releases: bump the
  version, dispatch the workflow.
- **Registry-quality CQL knowledge**: grow docs/CQL-FIELDS.md into the
  community's reference for what the OPS search index really supports.

## Non-goals

- Bulk data retrieval (thousands+ of records) — that is what the
  [official EPO bulk datasets](https://data.epo.org) are for; this tool stays
  a fair-use, interactive-scale client.
- Scraping any website — this client talks to the official OPS API only
  (see the sibling project `espacenet-cli` for the web channel).
