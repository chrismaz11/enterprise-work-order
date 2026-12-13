# Package validation

## Required pre-delivery sequence

Run these checks before describing a candidate as complete: skill format check (SKILL.md frontmatter has `name` and `description`), canonical-state validation, helper unit tests, lifecycle tests, positive and negative fixtures, secret/redaction tests, cross-reference and missing-file checks, unfinished-placeholder scan, forward test, package build, fresh extraction, full validation against extraction, SHA-256 manifest generation, package contents inventory, and final readiness report.

A mandatory failed check blocks `COMPLETE`. Repair and rerun the relevant check. A check that cannot be run is `BLOCKED` or `UNVERIFIED`; never convert it to a pass by implication.

## Deterministic package commands

```bash
python3 scripts/work_order.py package \
  --root /path/to/work-order \
  --output /path/to/artifacts/enterprise-work-orders.skill \
  --manifest /path/to/artifacts/file-manifest.sha256.json

python3 scripts/work_order.py validate-package \
  --package /path/to/artifacts/enterprise-work-orders.skill \
  --extract-to /tmp/enterprise-work-orders-extracted
```

The package is a ZIP-based `.skill` archive containing source resources and a SHA-256 manifest. Generated reports, prior packages, and caches are excluded. Fresh extraction validates archive path safety, required `SKILL.md`, manifest parseability, and the hash of every included file.

## Cross-reference and readiness reporting

Verify every file referenced from `SKILL.md` exists and every helper command documented in the instructions appears in `--help`. Scan canonical JSON for placeholders, contradictions, and credential-like content. The final report must separate `PASSED`, `FAILED`, `BLOCKED`, and `UNVERIFIED` checks; state whether the candidate is locally validated only; and print any installation or replacement command as **NOT RUN**.

Packaging is not installation. Candidate validation is not a production-readiness claim for a target application. Deployment, credential changes, external systems, and source or installed-skill replacement remain outside this workflow until separately authorized.
