# Quality lanes

Enterprise work orders V8.6 reference. Extracted from AGENTS.md §5. Load when: choosing lanes for an order, any red check or bug, and before running lanes R, S, V or O. The core AGENTS.md (§1–§3) still binds; where this file and the core differ, the stricter rule wins.

## Lane table (every order names the lanes it runs)

| Lane | When | What you do | Evidence |
|---|---|---|---|
| T tests first | every implementation | failing test first, then code; test matrix per criterion | red-then-green run; matrix with negative auth/tenant cases |
| A design | new component, service, data model | ADR with options and consequences | ADR file |
| D debug | any red check or bug | prove root cause before fixing | root cause recorded |
| U works as it looks | any UI | run the app; E2E click-through of every control; axe-core scan; Control & Journey audit (§7) | E2E results, a11y report, screenshots |
| R review | before completion | independent review by a fresh session or human that did not write the code | findings fixed or recorded as exceptions |
| S security | auth, RLS, tenant data, evidence, exports, outbound calls, dependencies | authz/RLS negative tests; repo's SAST and dependency audit; SBOM; pinned actions | findings with file and line; SBOM |
| E AI behavior | a change to a prompt, model, tool set, retrieval, routing or AI workflow; any claim that the AI works | error analysis on realistic traces; a golden set; one check per failure kind; before and after runs (`ai-evals.md`) | model id, prompt version, golden-set hash, sample size, scores and run-to-run spread |
| V verify | before any "done" claim | re-run every check fresh | command and result per criterion |
| O ship and run | release orders | deploy checklist, tested migration rollback, runbook, health/version endpoint, alerts | each artifact; deploy is a hard stop except the automatic `main` pipeline deploy after an opt-in auto-merge (`auto-merge.md`) |

Any order touching authentication, authorization or RLS, masked or confidential fields, an evidence or hashing chain, consent, exports, or an outbound data flow needs the independent review (lane R) recorded as evidence, or it is `INCOMPLETE`.

## Lane T: test verification standards

- Write the failing test first and record the red run, then the code and the green run. Keep a test matrix per criterion with negative auth and cross-tenant cases.
- Every test that counts as evidence must also pass the hollow-test guards (`hollow-test-guards.md`).
- Run the targeted tests for what you changed while iterating; run the full suite once before the PR and once for the evidence record.

## Lane D: diagnosis before any fix

1. Reproduce the failure and record the exact command, exit code and log tail.
2. State a root-cause hypothesis and the evidence that would prove or disprove it.
3. Prove the root cause (a failing test, a trace, a minimal repro) before changing code. A fix without a proven cause is not lane D evidence.
4. Fix the cause, not the symptom, and add a regression test that is red before the fix and green after it.
5. Record the root cause, the fix and the regression test in the order.
- If the same command fails twice the same way, stop retrying: diagnose (lane D) or report.

## Lane R: independent review with isolation

- The reviewer is a fresh session or human that did not write the code, working in a clean worktree checked out at the PR head.
- **Inputs (only these):** the clean `git diff` against the base branch; the order's acceptance criteria; the test, CI and scan outputs.
- **Never given:** writer scratchpads, plans, planning chatter, the conversation history, the writer's self-assessment or a summary of "what to look for." The brief states the criteria neutrally and never steers ("be adversarial about X" is steering). The reviewer forms its own view from the diff.
- **Output:** findings with file and line, each fixed or recorded as an exception. Record the exact inputs the reviewer received alongside the findings; a review that saw more than these inputs is not lane R evidence.
- Orders touching auth, RLS, tenant data, evidence chains, exports or outbound data also need lane S recorded.

## Lane V: verify

Before any "done" claim, re-run every check fresh and record the command and result per criterion. Cached or earlier-session results do not count.
