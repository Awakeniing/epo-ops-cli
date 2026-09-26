"""Fetch abstracts for every publication number in a text file (one per line).

Demonstrates using epo-ops-cli as a Python library. Consumes real OPS quota;
run `epo setup` first so credentials exist.

Usage:
    python examples/batch_abstracts.py numbers.txt
"""
import json
import sys

from epo_ops_cli.core.client import OpsClient
from epo_ops_cli.services.docs import DocsService


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: python examples/batch_abstracts.py numbers.txt")
    with open(sys.argv[1], encoding="utf-8") as f:
        pns = [line.strip() for line in f if line.strip()]
    if not pns:
        sys.exit("no publication numbers found in %s" % sys.argv[1])

    client = OpsClient()
    abstracts = DocsService(client).abstracts(pns)  # batched 10/request, 1s pauses
    for pn, text in abstracts.items():
        print("%s\n  %s\n" % (pn, text[:300]))
    print("quota state:", json.dumps(client.quota_state, ensure_ascii=False))


if __name__ == "__main__":
    main()
