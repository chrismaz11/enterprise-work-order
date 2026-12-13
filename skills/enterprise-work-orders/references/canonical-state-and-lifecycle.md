# Canonical state and lifecycle

## Canonical state

Use exactly one JSON file per work order. Its normative schema is `work-order.schema.json`; validate it using `scripts/work_order.py validate`. The standard-library engine performs structural, semantic, transition, completion, placeholder, contradiction, and credential-safety checks without PyYAML or silent fallback.

The state records the work-order ID and version; objective and title; project, repository, ownership boundary, governing instructions and contracts; request type and mode; lifecycle status; requester and approvers; authorization and protected resources; assumptions and provenance-backed decisions; unresolved questions; requirements, criteria, slices, dependencies, risks, evidence, gates, blockers, approved exceptions, change log, and final decision.

## State machine

| Current state | Allowed next state | Meaning |
|---|---|---|
| `DRAFT` | `AWAITING_DECISIONS`, `APPROVED`, `BLOCKED` | Intake is incomplete or ready for authority. |
| `AWAITING_DECISIONS` | `APPROVED`, `BLOCKED`, `INCOMPLETE` | A material decision remains. |
| `APPROVED` | `IN_PROGRESS`, `BLOCKED` | Scope and authority are sufficient. |
| `IN_PROGRESS` | `VALIDATING`, `BLOCKED`, `INCOMPLETE` | Safe authorized work is being executed. |
| `VALIDATING` | `COMPLETE`, `APPROVED_EXCEPTION`, `BLOCKED`, `INCOMPLETE`, `IN_PROGRESS` | Verification is occurring or repairs continue. |
| `BLOCKED` | `AWAITING_DECISIONS`, `APPROVED`, `IN_PROGRESS`, `INCOMPLETE` | An external dependency or owner decision stopped affected work. |
| `INCOMPLETE` | `IN_PROGRESS`, `AWAITING_DECISIONS`, `BLOCKED` | Work or mandatory verification remains. |
| `APPROVED_EXCEPTION` | none | Owner approved named unmet criteria; this is not a pass. |
| `COMPLETE` | none | Every mandatory criterion has sufficient passing evidence. |

The engine rejects all transitions not listed. `PLANNING` and `REVIEW` modes cannot move to `IN_PROGRESS`; create or approve an implementation order instead.

## Evidence rules

Record each evidence item against one acceptance criterion with a command or observation, concise result, outcome, and environment.

| Label | Meaning | Can satisfy |
|---|---|---|
| `LOCAL` | Developer machine or isolated workspace | `LOCAL` only |
| `CI` | Automated continuous integration | `LOCAL`, `CI` |
| `PREVIEW` | Disposable preview environment | `LOCAL` through `PREVIEW` |
| `STAGING` | Staging or production-like controlled environment | `LOCAL` through `STAGING` |
| `LIVE` | Production environment | All environment levels |
| `BLOCKED` | Required evidence cannot be produced | No criterion |
| `UNVERIFIED` | Claim lacks sufficient evidence | No criterion |

The environment hierarchy above applies to ordinary orders. Final product acceptance uses the exact environment named for each approved journey.

A lower environment cannot prove a higher one. A local passing test never proves preview, staging, or live behavior. Use positive, negative, persistence, permission, and end-to-end user-journey evidence whenever the criterion applies.

## Completion rules

Run `check-criteria` before `advance --to COMPLETE`. It succeeds only if every mandatory criterion has a `PASS` record at or above its required environment. `COMPLETE` is rejected when any mandatory criterion is missing, failed, blocked, unverified, or only evidenced below the required environment.

### Final product acceptance

Initialize the book's final order with `init --product-acceptance` and the ordinary required init arguments. Populate its mandatory journey criteria before approval. Use the following sequence with the actual owner decision, candidate commit, environment and evidence; sample variable names stand for those values.

```sh
python3 "$ENGINE" approve-baseline --state "$STATE" --approver "$OWNER" --approval-id "$DECISION"
python3 "$ENGINE" select-candidate --state "$STATE" --revision "$COMMIT"
python3 "$ENGINE" record-evidence --state "$STATE" --criterion "$JOURNEY" --revision "$COMMIT" \
  --environment "$ENVIRONMENT" --outcome "$OUTCOME" --command "$CHECK" --summary "$OBSERVATION"
python3 "$ENGINE" check-criteria --state "$STATE"
```

Record approval only after receiving it. For the selected candidate, the most recently recorded applicable result controls each journey. Keep failed observations and append reruns. Select the new commit after a repair and capture its evidence. When mandatory criteria change, obtain and record a new baseline approval. An empty baseline, different revision or different environment cannot establish completion. The engine checks the evidence record; the reviewer inspects the underlying observation.

Use `BLOCKED` only for a genuine external dependency or required owner decision; state exactly what decision or dependency is needed. Use `INCOMPLETE` when implementation or mandatory verification remains. Use `APPROVED_EXCEPTION` only after `record-exception` records the owner, approval ID, named criterion, and rationale. An exception remains distinguishable from a pass.

## Resumption

Load and validate the existing JSON file. Review slices, decisions, approvals, blockers, and criterion evidence. Continue only unfinished safe work. Do not repeat completed commands or recreate recorded decisions. If the repository is now dirty, preserve it and re-establish authorized work locations before editing.
