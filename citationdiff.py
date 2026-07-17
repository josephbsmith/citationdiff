#!/usr/bin/env python3
"""Claim-version gate for sourced Markdown."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


MARKER = re.compile(r"<!--\s*claim:([A-Za-z0-9._-]+)\s*-->\s*(.*)")


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def digest(text: str) -> str:
    return hashlib.sha256(normalize(text).encode()).hexdigest()


def claims(path: str | Path) -> dict[str, str]:
    result = {}
    current_id = None
    buffer = []
    for line_number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        match = MARKER.search(line)
        if match:
            if current_id:
                result[current_id] = normalize(" ".join(buffer))
            current_id, first = match.groups()
            if current_id in result:
                raise ValueError(f"{path}:{line_number}: duplicate claim {current_id}")
            buffer = [first]
        elif current_id and not line.strip():
            result[current_id] = normalize(" ".join(buffer)); current_id = None; buffer = []
        elif current_id:
            buffer.append(line)
    if current_id:
        result[current_id] = normalize(" ".join(buffer))
    return result


def ledger(path: str | Path) -> dict[str, Any]:
    file = Path(path)
    return json.loads(file.read_text(encoding="utf-8")) if file.exists() else {"schema": "citationdiff/v1", "claims": {}}


def verify(manuscript: str | Path, ledger_path: str | Path, claim_id: str, source: str, locator: str) -> None:
    current = claims(manuscript)
    if claim_id not in current:
        raise ValueError(f"claim {claim_id!r} not found")
    data = ledger(ledger_path)
    data["claims"][claim_id] = {
        "text_sha256": digest(current[claim_id]),
        "verified_utc": datetime.now(timezone.utc).isoformat(),
        "source": source,
        "locator": locator,
    }
    Path(ledger_path).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def check(manuscript: str | Path, ledger_path: str | Path) -> list[str]:
    current, data = claims(manuscript), ledger(ledger_path).get("claims", {})
    problems = []
    for claim_id, text in sorted(current.items()):
        if claim_id not in data:
            problems.append(f"{claim_id}: not verified")
        elif data[claim_id].get("text_sha256") != digest(text):
            problems.append(f"{claim_id}: wording changed after verification")
        elif not data[claim_id].get("source") or not data[claim_id].get("locator"):
            problems.append(f"{claim_id}: verification lacks source or locator")
    for claim_id in sorted(set(data) - set(current)):
        problems.append(f"{claim_id}: verified claim no longer exists")
    return problems


def compare(before: str | Path, after: str | Path, ledger_path: str | Path) -> dict[str, Any]:
    old, new = claims(before), claims(after)
    verified = ledger(ledger_path).get("claims", {})
    return {
        "added": sorted(set(new) - set(old)),
        "removed": sorted(set(old) - set(new)),
        "changed": sorted(claim_id for claim_id in set(old) & set(new) if digest(old[claim_id]) != digest(new[claim_id])),
        "currently_invalid": [problem.split(":", 1)[0] for problem in check(after, ledger_path)],
        "verified_count": len(verified),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__); commands = parser.add_subparsers(dest="command", required=True)
    record = commands.add_parser("verify"); record.add_argument("manuscript"); record.add_argument("ledger"); record.add_argument("claim"); record.add_argument("--source", required=True); record.add_argument("--locator", required=True)
    gate = commands.add_parser("check"); gate.add_argument("manuscript"); gate.add_argument("ledger")
    delta = commands.add_parser("diff"); delta.add_argument("before"); delta.add_argument("after"); delta.add_argument("ledger")
    args = parser.parse_args()
    if args.command == "verify": verify(args.manuscript, args.ledger, args.claim, args.source, args.locator); print(f"verified {args.claim}")
    elif args.command == "check":
        problems = check(args.manuscript, args.ledger)
        if problems: print("\n".join(problems)); raise SystemExit(1)
        print("all claims verified at current wording")
    else: print(json.dumps(compare(args.before, args.after, args.ledger), indent=2))


if __name__ == "__main__": main()

