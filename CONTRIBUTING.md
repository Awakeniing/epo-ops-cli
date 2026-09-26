# Contributing

Welcome! This project serves "people who need to search patents" — whether or
not you write code, there are important ways to contribute. English or Chinese
both fine; 中文也可。

## What you can do (roughly by scarcity)

> **Agent contributors**: if you are an AI agent working on behalf of a user,
> your feedback/PR flow lives in [AGENTS.md](AGENTS.md#contribution-protocol-how-agents-give-feedback)
> — in short: prefix issues/PRs with `[agent]` and declare what generated them
> and what was tested. Human maintainers give the final review.

1. **Patent-searcher needs & acceptance** (no coding required): bring real
   search scenarios, try new commands against the live service, critique
   output formats, write use-case docs. Search expertise is the scarcest
   resource here.
2. **Docs**: fix stale wording, translate, write tutorials and field guides.
3. **Code**: bug fixes, new commands, output formats (CSV/NDJSON), a local
   cache, an MCP server mode. See [ROADMAP.md](ROADMAP.md) for claimable items.
4. **Tests**: the offline suite runs in CI; live-service integration tests and
   edge-case fixtures are always wanted.

## Development environment

```bash
git clone https://github.com/Awakeniing/epo-ops-cli.git
cd epo-ops-cli
pip install -e ".[dev]"

# Run the test suite (same as CI: fully offline synthetic data — no key, no network)
python -m pytest tests/ -q

# Real-service smoke (consumes your quota; needs credentials from `epo setup`)
epo search "txt=coffee" --n 3 --json
```

## Project layout

```
epo-ops-cli/
├── AGENTS.md                     # operating manual for AI agents
├── pyproject.toml                # packaging; console entry point: epo
├── src/epo_ops_cli/
│   ├── cli.py                    # argparse commands, human + --json output
│   ├── core/
│   │   ├── client.py             # OAuth2 token cache, request primitive,
│   │   │                         #   quota-header parsing, local usage log
│   │   ├── cql.py                # official field whitelist + CQL builder
│   │   └── numbers.py            # publication-number formats
│   └── services/
│       ├── search.py             # search / total hits / citation refs
│       ├── docs.py               # claims, description, batched abstracts
│       └── classification.py     # CPC browse / keyword lookup / mapping
├── tests/                        # offline synthetic suite (what CI runs)
└── docs/
    ├── OUTPUT-CONTRACT.md        # frozen exit codes + JSON fields
    ├── CQL-FIELDS.md             # annotated field catalogue (live-verified)
    └── QUOTA-AND-FAIR-USE.md     # quota and fair-use guidance
```

Change conventions:

- **New commands**: must support `--json`; JSON field names are frozen per
  docs/OUTPUT-CONTRACT.md; add tests; document the command in README.
- **Field whitelist** (`core/cql.py`): changes must cite live-service evidence
  (actual request/response) in the PR and update docs/CQL-FIELDS.md. This is
  the project's guardrail — no unverified entries.
- **Transport** (`core/client.py`): no automatic retries (timed-out requests
  may already have consumed quota); keep the local usage log intact.
- Dependencies: the runtime footprint is deliberately one package
  (`requests`). Proposals to add dependencies need strong justification.

## Submitting

- One PR = one thing; describe how to reproduce/verify.
- CI must be green (the offline matrix).
- User-visible changes get a `CHANGELOG.md` entry.

## Decision-making

Everyday changes: lazy consensus (48h without objection). Breaking changes
(removing commands/fields, new dependencies, whitelist edits) need a second
maintainer's approval. Highest court: real utility for patent searchers plus
long-term friendliness to EPO services.

## Conduct

Be kind and assume good faith across experience levels. Maintainers will act
on harassment.

## Security

Never report security issues in public issues — see [SECURITY.md](SECURITY.md).
