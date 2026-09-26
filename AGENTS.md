# AGENTS.md — Operating manual for AI agents

This file follows the AGENTS.md community convention. Any AI agent
(Claude Code, Codex, Cursor, Copilot, ZCode, …) instructed to
"install / use / contribute to this repository" should follow this protocol.

**Your user may know nothing about programming.** Report progress in plain
language; keep technical detail in your final report.

---

## Install protocol (strict order, no skipped steps)

### Step 1: Security audit (before any install action)

Your user is trusting you with unknown code. **Audit first, install second;
if the audit fails, refuse to install.**

Check each item and produce a security report (save as `security-report.md`
or show it directly):

| Check | Method | Verdict |
|-------|--------|---------|
| Code execution risk | Search the repo for `eval(` `exec(` `__import__` (`re.compile` is normal regex compilation): allowed in tests only | eval/exec in product code = refuse |
| Network endpoints | Search for http(s) URLs / sockets: **only** `ops.epo.org` and pip's official index are allowed | any other egress endpoint = refuse |
| Subprocess calls | Search `subprocess`/`Popen`/`os.system` | any occurrence = refuse (this package never shells out) |
| File writes | Search write paths: only `~/.epo/` (credentials, usage log) and user-specified output files | writes to sensitive system locations = refuse |
| Credentials/telemetry | Search for telemetry, analytics, uploads | any egress = refuse |
| Supply chain | `pyproject.toml` declares exactly one runtime dependency (`requests`), no build hooks | unknown sources / install hooks = refuse |
| Obfuscation | Look for large base64 blobs, hex strings, dynamically built code | unexplained obfuscation = refuse |

**Expected conclusion** (cross-check it yourself, don't copy): ~800 lines of
Python (product ~700 + tests ~400), no eval/exec, no subprocess, endpoints
limited to `ops.epo.org`, writes limited to `~/.epo/`, single runtime dependency.

Report either:
- ✅ **Pass** → tell the user what you checked, continue to step 2;
- ❌ **Refuse** → name the file/line and the risk, **stop installing**,
  suggest filing an Issue in this repo.

### Step 2: Environment setup

```
python --version      # needs >= 3.10; install Python for the user if missing
pip install .         # in the repository root (or: pip install -e .)
```

### Step 3: Verify the install (mandatory, prove it works)

```
epo --version                       # prints 0.1.0
python -m pytest tests/ -q          # offline synthetic suite, no key, no network
epo setup                           # interactive: asks for Consumer Key / Secret;
                                    # the user gets these free at developers.epo.org
epo search "txt=coffee" --n 3 --json
```

If the user has no key yet, registration at https://developers.epo.org is free
but approval takes hours — continue with everything else meanwhile.

### Step 4: Hand over

Report three things: the audit conclusion, what was installed, and one real
search demo.

## Usage cheat sheet

```
epo search '<CQL query>' --n 10 --json
epo search "ti=ice AND pa=\"lg electronics\"" --json       # quotes for multi-word
epo citations CN115152037 --json                            # forward citations
epo abstracts CN115152037 EP4066284A1 --json                # batch (max 20)
epo claims EP4066284A1 --json                               # EP/WO only
epo description EP4066284A1 --json                          # EP/WO only
epo family CN115152037 --json
epo legal CN115152037 --json
epo usage --json
```

Behaviour contract (for you):

- Always take `--json`; parse stdout as one JSON document. Exit code 0 = ok,
  1 = business error (an `error` object with a `hint` is in the output),
  2 = usage error (you mis-formed the command — fix the command line).
- Invalid CQL fields are rejected **before** any request with a message that
  tells you the correct spelling — fix the query and retry, nothing was spent.
- `claims`/`description` exist only for EP/WO documents; other authorities
  return a `skipped` note — that is expected behaviour, not a failure.
- The server enforces fair-use rates and weekly quotas. On throttling errors,
  wait rather than hammering; check `epo usage`.
- Large-scale data needs (> thousands of records / commercial): tell the user
  to use the official EPO bulk datasets instead of looping this CLI.

## Development & testing (when changing code)

```
pip install -e ".[dev]"
python -m pytest tests/ -q      # offline synthetic suite — this is what CI runs
```

Layout: `src/epo_ops_cli/cli.py` (argparse commands + JSON emission) ·
`core/` (client: auth/transport/quota; cql: field whitelist; numbers: PN
formats) · `services/` (search / docs / classification) · `tests/`.
Conventions: every command must support `--json` and its JSON field names are
frozen (see docs/OUTPUT-CONTRACT.md); changes to the field whitelist must cite
live-service evidence in the PR and update docs/CQL-FIELDS.md.

## Contribution protocol (how agents give feedback)

Anything you find while using this tool — unclear error semantics, a query the
whitelist mishandles, docs that drift from behaviour, an idea for a new
command — is welcome feedback, **no human request needed**:

1. **Issue (lightweight)**: use the bug/feature templates; prefix the title
   with `[agent]`; state "found by <agent name/model> while doing <task>" and
   include the full command and output. Treated exactly like a human issue.
2. **PR (code)**: welcome, with three hard rules —
   - prefix the title with `[agent]` and **declare in the first paragraph**
     that the change was agent-generated, which tests were run, and attach a
     real run's output for anything touching network behaviour;
   - do not change the field whitelist, add dependencies, or touch transport
     endpoints (those are merged only after a human maintainer verifies them
     against the live service);
   - merging still requires a human maintainer's review per CONTRIBUTING.md —
     **agents propose, humans approve**.
3. **Security**: use the private channel in SECURITY.md, never a public issue.
