# Changelog

All notable changes to this project are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and the project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Fixed

- Document summaries now recognise abstracts inside bibliographic data.
  Both summaries and bulk extraction match the exact XML local name `abstract`.

## [0.1.0] — initial public release

### Added

- Commands: `setup`, `search`, `citations`, `abstracts`, `claims`,
  `description`, `family`, `legal`, `usage`.
- `--json` machine-readable output on every data command, with a frozen
  output contract (exit codes 0/1/2, stdout=data / stderr=diagnostics,
  field names only ever added): docs/OUTPUT-CONTRACT.md.
- Built-in guardrails:
  - CQL field whitelist (calibrated against the live service) rejects
    invalid queries before any request is sent;
  - coverage awareness — `claims`/`description`/`fulltext` on non-EP/WO
    documents return a clear `skipped` note instead of a 404;
  - batch abstracts are grouped (10/batch) with a pause between batches;
  - no automatic retries (a timed-out request may already have consumed
    quota).
- Credential handling: interactive `setup`, storage in `~/.epo/ops_config.json`,
  OAuth2 token caching, per-request local usage log, `usage` command for
  official quota stats.
- Python library use: `from epo_ops_cli.core.client import OpsClient` etc.
- Offline test suite (synthetic XML, no network) + CI matrix
  (Linux/Windows/macOS × Python 3.10–3.13).
- Docs: annotated CQL field catalogue, quota & fair-use guide, output
  contract; AGENTS.md protocol for AI agents.
