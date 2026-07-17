#!/usr/bin/env python3
import tempfile
from pathlib import Path

from citationdiff import check, claims, compare, verify


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp); old, new, ledger = root / "old.md", root / "new.md", root / "ledger.json"
    old.write_text("<!-- claim:C1 --> The rate was 10 percent.[^s]\n", encoding="utf-8")
    new.write_text("<!-- claim:C1 --> The rate was 12 percent.[^s]\n\n<!-- claim:C2 --> The policy began in May.[^p]\n", encoding="utf-8")
    assert claims(old) == {"C1": "The rate was 10 percent.[^s]"}
    verify(old, ledger, "C1", "source-s", "p. 1")
    assert check(old, ledger) == []
    assert check(new, ledger) == ["C1: wording changed after verification", "C2: not verified"]
    report = compare(old, new, ledger)
    assert report["added"] == ["C2"] and report["changed"] == ["C1"]

print("CitationDiff check passed")
