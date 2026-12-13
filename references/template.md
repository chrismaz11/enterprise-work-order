# Work order template

Copy this structure for every full work order. Trim rows you do not need; do not drop sections — an empty section is a signal worth seeing ("no constraints identified" is information).

```markdown
# WO-<YYYY-MM-DD>-<slug>: <Title>

| Field | Value |
|---|---|
| Status | Draft → Approved / Approved (unattended) → In progress → Done / Blocked |
| Date | <YYYY-MM-DD> |
| Requested by | <who asked> |
| Source | <contract §, SOW clause, ticket id, or "conversation"> |
| Repo / system | <where the work lands> |
| Effort class | S / M / L — declared at draft; if actual spend runs past ~2× the class, pause and report |
| Guardrails | pack v<N> applies (<path to pack>) |

## 1. Objective
<One or two sentences: what is being built and the business outcome or obligation it serves.>

## 2. Context
<What was actually read or inspected before drafting: files, modules, docs, contracts, ADRs, config. Pointers, not prose.>

## 3. Scope & work locations
**In:** <what this order covers>
**Out:** <adjacent work explicitly excluded>
**Paths in play:** <concrete files/dirs where the work happens — from the sweep, confirmed at the confirmation step>
**Do not touch:** <paths explicitly off limits>

## 4. Dependencies
**Depends on:** <WO ids that must complete first — or "None — standalone order">
**Enables:** <WO ids unblocked by this order>
**Shares:** <components used by several orders — e.g. "audit trail with WO-…, WO-…"; candidates for extraction into their own order>

## 5. Tool & permission envelope
| Grant | Status | Note |
|---|---|---|
| <e.g. install dependencies> | Allowed / Ask-first / Disallowed | <granted at confirmation / pack default / owner said> |
**Execution model/effort:** <in-session default | delegate mechanical stages to <tier> agent sessions | high-effort verify pass> — applied where the environment supports model selection; advisory otherwise.

## 6. Constraints
<Security, tenancy, compliance, stack, data handling, performance beyond the pack defaults.>

## 7. Assumptions & open questions
| # | Item | Type | Default taken | Material? |
|---|---|---|---|---|
| A1 | <unknown> | Assumption | <the default chosen> | No |
| Q1 | <unknown> | Open question | — | Yes — changes <architecture/scope/cost/security/compliance> |

## 8. Acceptance criteria
| # | Criterion (testable) | Source |
|---|---|---|
| C1 | <observable, provable statement> | <SOW §x.y / ticket / user's words> |

## 9. Verification plan
<The tests to run and evidence to produce, mapped to the criteria: unit/integration/e2e, authz/RLS checks, manual checks, commands.>

## 10. Guardrails & stop conditions
Guardrails: pack v<N> applies. Task-specific additions only:
<extra tripwires for this order — e.g. "scope growth beyond §3 → propose new order", "SOW ambiguity on E-3 → ask">

## 11. Risks
<Top risks and their mitigations. Include residual risk you are accepting.>
```

## Completion report

Append this to the same file when closing the order (Status: Done or Blocked):

```markdown
---
## Completion report — <YYYY-MM-DD>

**Final status:** Done (every mandatory criterion passed) | Done with accepted exceptions (each exception named below with the user's approval cited) | Incomplete (work remains) | Blocked (<what decision is needed>)

**What changed:** <files, migrations, infra, config — with paths>

**Actual spend:** <tokens and wall-clock where measurable> vs declared effort class <S/M/L>

**Evidence:**
| Criterion | Result | Evidence |
|---|---|---|
| C1 | Pass / Fail / Not validated | <test names, exit codes, log tails — cite, don't paste full logs> |

**Envelope compliance:** <stayed inside work locations and permission envelope? any ask-first grants used?>

**Deviations & discoveries:** <scope adjustments made and why, adjacent work found>

**Not validated:** <anything asserted but not proven, and why>

**Residual risks:** <what remains open>

**Follow-ups:** <candidate next work orders>
```

## Index file

`work-orders/INDEX.md` — create with this header if missing, append one row per order, update the row on status change:

```markdown
# Work order index

| ID | Title | Status | Date | Source |
|---|---|---|---|---|
```
