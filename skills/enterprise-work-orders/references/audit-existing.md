# Audit existing software before finishing it

Enterprise work orders V8.8 reference. Load when: finishing, hardening, taking over or assessing software that already exists; "what is left to do"; planning a completion book for existing code. The core AGENTS.md (§1–§3) still binds; where this file and the core differ, the stricter rule wins.

Orders written from intent miss what is already there, faked or half-built. For existing software, audit first. The audit is a `REVIEW`-mode order: it changes no code and produces one artifact, a **gap register** (JSON). Fixing is separate: each fix is its own order, built from the register.

## Rules

- **Read-only.** Never change the system under audit, never touch production data, never open real client records (AI-tool data boundary). Use synthetic or redacted data.
- **Evidence per gap, with its environment.** Reading code proves `LOCAL` only. A claim about the live system needs `LIVE` evidence; until then it is `UNVERIFIED`. Record the exact command or file and line so a second session can re-run it.
- **Say what you did not look at.** The register declares `coverage.areas_checked` and `coverage.areas_not_checked`. An audit that finds nothing is more likely incomplete than perfect.
- **Observe before ranking.** A CRITICAL or HIGH gap on `UNVERIFIED` evidence alone gets a warning from the validator. Go and observe it, or lower the rank.
- **A gap closes only with fix evidence** (`kind: "fix"`) at the gap's required environment (default `CI`; use `LIVE` for anything a user touches). A merged PR is not that evidence.
- **No compliance verdicts.** Report specific controls with specific evidence, never "compliant".

## What to look at (generic checklist; add the project's own)

| Area | Look for |
|---|---|
| tenancy | every tenant-data table has row security, a policy per scope and a cross-tenant test; the tenant id comes from the verified session, never the request body |
| auth | every route sits behind authentication; no default or hardcoded credentials; admin comes from verified claims only |
| data | mock, seed or sample data reachable from production code paths; screens that render without a real read; fields that are stored but never read |
| ui | every control inventoried and traced to a persisted result (use `audit-workflow`); empty, error and recovery states |
| ai | prompts, tools, fallbacks and routing written down; evals exist and run (`ai-evals.md`); who can change a prompt |
| infra | deployed config matches the target register (`targets.json`); secrets only in the secrets manager; the health endpoint reports the running commit |
| ops | alerts, backups, a restore that was actually tried, a runbook, an owner for each |
| tests | skipped or placeholder tests, tests that never call product code, tests run as a superuser (`hollow-test-guards.md`) |
| docs | claims in code, copy or documents (certifications, "complete", "secure") that nothing proves |

## Method

1. Sweep once; list the areas that apply and declare the ones you will skip.
2. For each area, find before reading (`rg`/`git grep`), then read only the lines you need. Record the command.
3. One gap per observed problem: `id`, `area`, `severity`, `status`, `title`, `evidence` list (observations, later fixes), and the `order` that handles it.
4. Validate: `python3 "$ENGINE" check-gap-register --register <file> --output <findings.json>`. It fails (exit 1) on any CRITICAL finding.
5. Keep the register in the project, not in this skill. It describes one product and may name its parts.

## Turning the register into work

- Group gaps into a book. Build order is a property of the whole book: gaps that other fixes depend on (shared tenancy, auth, the AI layer) come first (`book.md`).
- Every fix order cites the gap ids it closes. Closing a gap updates the register: status `FIXED`, a `fix` evidence item, the order id.
- Re-run the same commands at each phase gate and diff against the last register. New gaps are normal; silent ones are not.
- Status words: `OPEN`, `IN_ORDER`, `FIXED`, `ACCEPTED` (needs an owner-approved exception), `NOT_A_GAP` (needs a reason).

A synthetic example is in `fixtures/gap-register.json`.
