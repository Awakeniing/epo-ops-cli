<!-- Agent-generated PRs: title prefix `[agent]` + first paragraph declares
     agent generation, tests run, and a real-run output for network behaviour
     changes (per AGENTS.md). -->

## What & why

<!-- One PR = one thing. Link the issue if there is one. -->

## How to verify

<!-- Exact commands a reviewer can run, e.g. `python -m pytest tests/ -q`. -->

## Checklist

- [ ] Offline tests pass (`python -m pytest tests/ -q`)
- [ ] `--json` fields follow docs/OUTPUT-CONTRACT.md (additive only)
- [ ] Whitelist changes (core/cql.py) cite live evidence + update docs/CQL-FIELDS.md
- [ ] docs/README updated where behaviour changed
- [ ] CHANGELOG.md entry added
