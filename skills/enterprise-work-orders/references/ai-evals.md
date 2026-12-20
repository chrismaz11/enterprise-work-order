# Lane E: prove the AI behaves

Enterprise work orders V8.8 reference. Load when: an order touches a prompt, model, tool set, retrieval, routing, fallback or any AI workflow; or anyone says "the AI works". The core AGENTS.md (§1–§3) still binds; where this file and the core differ, the stricter rule wins.

Passing unit tests do not show that an AI feature behaves. Its output varies, so its behavior has to be measured on realistic cases, before and after every change.

## The lane

1. **Error analysis first.** Read real or realistic conversations (traces) until new reads stop turning up new kinds of failure. Name each failure kind in the project's own words. Do not start from a generic rubric.
2. **One check per failure kind,** with a pass/fail criterion written down. Prefer a code check (schema, required field, forbidden content, correct tool called) over a model grader. Where a model grades, compare it with human labels on a sample and record the agreement; an ungraded grader is a guess.
3. **A golden set** in the repo: versioned, hashed, built from synthetic or redacted cases (AI-tool data boundary). Real client text never goes in. Failures found later are added to it.
4. **Thresholds before results.** Put the pass rate and the sample size in the order's acceptance criteria before running. Changing a threshold after seeing the score is a new recorded decision.
5. **Run before and after every change** to a prompt, model, tool or route. Record the model id, prompt version, golden-set hash, sample size, scores and run-to-run spread (repeat the run). One lucky run is not evidence.
6. **Safety cases are part of the set:**
   - prompt injection through every untrusted input the AI reads;
   - the three-part trap: private data, untrusted content and a way out together. If the feature has all three, remove one;
   - one tenant's data never appears in another's output;
   - actions the project stages for a human (quotes, payments, outbound messages) are staged, never sent by the AI;
   - the AI says "I don't know" and escalates rather than inventing.
7. **Budgets.** Set a cost and latency ceiling per request and check them in the same run.
8. **After release, sample live conversations** on a schedule and feed new failures back into the golden set. This is `LIVE` evidence; an offline eval never satisfies it.

## Recording evidence

Use `record-evidence` against the criterion. `LOCAL` or `CI` for offline runs on the golden set; `STAGING` or `LIVE` for sampled real traffic. Put the command, the golden-set hash and the scores in the evidence summary.

## Not evidence

A vibe check or demo; a set written by the model under test with no human review; tuning on the same cases you report; a changed threshold; a model grader nobody checked against people.

## Basis (read 2026-12-20; checked against this project's needs, not copied)

- Practitioner method: Hamel Husain and Shreya Shankar teach error analysis on real traces before writing graders. Proof type: published method others can rerun; their usage figures are self-reported.
- Standards body: the OWASP guidance for agentic applications (December 2025) stresses granting an agent the least agency it needs and observing what it does.
- Practitioner argument: Simon Willison's account of the combination of private data, untrusted content and an outbound path as the core prompt-injection risk.
- Vendor guidance: Anthropic's engineering writing favors simple, composable agent patterns; treat it as a vendor view, not a measurement.
