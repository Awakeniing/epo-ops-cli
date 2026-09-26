# Quota and fair-use guide

## Getting access

OPS is EPO's official free API. Register an app at
https://developers.epo.org (free), then run `epo setup` and paste your
Consumer Key / Consumer Secret. Approval of new registrations takes from
minutes to several hours — plan ahead.

## How EPO meters you

- **Registered apps** get a data-volume quota per week and are subject to
  request-rate fair use. The response header `X-Throttling-Control` on every
  call tells you your current standing; this tool parses it into
  `client.quota_state`.
- **Auth tokens** live ~20 minutes; the client caches and reuses them so your
  secret is only ever sent to the authentication endpoint.
- `epo usage` shows the official statistics for today's consumption.

## What burns quota fastest

1. Re-running searches with tweaked wording instead of iterating on one query.
   The hit **total** is returned with every search — use it to narrow before
   fetching.
2. Fetching abstracts one document at a time. Use
   `epo search '...' --json` (abstracts ride along with the search) or
   `epo abstracts` (10 per bulk request).
3. Automatic retries after timeouts. A timed-out request may already have
   been counted; this tool never retries automatically for that reason.

## Fair use in one line

Personal/research-scale automated access is tolerated; sustained or bulk
retrieval belongs on official channels. If you routinely need thousands of
records, use [EPO bulk data sets](https://data.epo.org) — they exist exactly
for that. See also the [EPO fair-use charter](https://www.epo.org/en/legal/fair-use.html).

## This tool's built-in manners

- Search ranges are capped (max 100 per request via `X-OPS-Range`).
- Bulk abstracts: 10 per POST, 1 second between batches.
- Invalid queries are rejected locally before any request.
- No automatic retries.

## Disclaimer

This is an independent, non-official client. It is not affiliated with or
endorsed by the EPO. API changes on EPO's side can break functionality; the
local usage log (`~/.epo/ops_usage.log`) records every request your machine
made, which helps diagnose quota surprises.
