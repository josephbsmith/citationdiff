# CitationDiff

Invalidate a factual claim's prior verification when its wording changes.

Mark a Markdown paragraph with a stable claim ID:

```markdown
<!-- claim:C001 --> The clearing house opened in 1853.[^annual-report]
```

Record a human source check, then use the same command in CI:

```sh
python3 citationdiff.py verify manuscript.md ledger.json C001 \
  --source annual-report --locator "p. 14"
python3 citationdiff.py check manuscript.md ledger.json
python3 citationdiff.py diff old.md new.md ledger.json
```

The ledger stores the normalized claim-text hash, source ID, locator, and verification timestamp. The
check fails for a new, missing, or changed claim until a human verifies it again. CitationDiff does not
decide whether a source is true or whether the cited passage really supports the claim.

`github-action-example.yml` shows the minimal CI invocation.

## Check

```sh
python3 test_citationdiff.py
```

