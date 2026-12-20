---
name: enterprise-work-orders
description: "Create, execute, verify, resume, and close enterprise work orders for software changes, readiness reviews, and operational tasks. Use whenever a request needs durable scope, authorization, implementation, validation, evidence, approval gates, or production-readiness decisions: multi-file changes, new features, services, endpoints or integrations, anything touching auth, tenancy, migrations, money, external communication, deletion, or evidence/crypto handling, anything tied to a contract, SOW, ticket or RFP, and any 'plan the whole thing' build. Do not use for a one-file mechanical change (rename, copy tweak, version bump): handle that as a mini work order (references/work-orders.md)."
---

# Enterprise Work Orders V8.8

A request says "build X". A work order says what X is for, what binds it, where the work happens, what tools it may use, how both sides will know it is done, and when to stop and ask.

Works with Claude Code, Codex and any agent that reads `SKILL.md` and `AGENTS.md`. Licensed Apache-2.0; installation and source: https://github.com/chrismaz11/enterprise-work-order

Paths are relative to this skill's folder (for example `.claude/skills/enterprise-work-orders/` or `.agents/skills/enterprise-work-orders/`) unless they start with `work-orders/`, the project-level folder at the repository root.

```bash
ENGINE=<skill folder>/scripts/work_order.py
python3 "$ENGINE" --help
```

## Load on trigger (read the whole file once triggered)

| File in `references/` | Load when |
|---|---|
| `work-orders.md` | weighing mini vs full vs book; a contract, SOW, ticket or client requirement is an input |
| `intake-and-authorization.md` | intake record, authorization table, dirty repository, secrets |
| `canonical-state-and-lifecycle.md` | state transitions, evidence, exceptions, completion, final product acceptance, resuming |
| `quality-lanes.md` | choosing lanes; any red check or bug; lanes R, S, V, O |
| `hollow-test-guards.md` | writing a test, or counting a test result as evidence |
| `ui-control-journey.md`, `acceptance-and-workflow-audit.md` | any UI, screen, email, PDF, export or generated document; dashboards and apps |
| `regulated-data.md` | the project handles client, tenant, pilot, evidence or other regulated data |
| `targets-and-trackers.md` | before any action on an external system; tracker sync |
| `continuity.md` | session start or end; resuming; status view |
| `grill.md` | before drafting a full order or a book; before autopilot, unattended building or auto-merge; the owner says "grill me" |
| `research.md` | choosing an approach, library, API or data model; autopilot; dependency upkeep |
| `audit-existing.md` | finishing, hardening or taking over existing software; "what is left to do"; a gap inventory (a `REVIEW` order) |
| `ai-evals.md` | an order touching a prompt, model, tool, retrieval or AI workflow; any claim that the AI works (lane E) |
| `unattended-runs.md` | any run without the owner present: scheduled, cloud or overnight; autopilot |
| `auto-merge.md` | about to merge a PR, only if the project's `AGENTS.md` turned auto-merge on |
| `book.md`, `rfp.md` | book mode; answering an RFP, RFQ, tender or security questionnaire |
| `template.md`, `guardrails.md` | drafting an order; the guardrails pack |
| `package-validation.md` | packaging or delivering this skill itself |

Project-specific rules belong in the repository's own `AGENTS.md` or `AGENTS.local.md`, never in this skill.

## Route first

Before action, identify the owner, project and repository, governing instructions or contracts, environment, dirty-repository state, protected locations, request type, execution mode, authorization boundary and material unknowns (`intake-and-authorization.md`).

| Mode | Allowed outcome | Rule |
|---|---|---|
| `PLANNING` | Durable state and plan | Do not execute implementation. |
| `REVIEW` | Findings and evidence | Do not claim readiness beyond the evidence environment. |
| `IMPLEMENTATION` | In-scope edits, repair, tests, and evidence | Continue safe authorized work; do not stop at prose. |
| `VALIDATION` | Reproducible checks and evidence | Do not silently repair without implementation authority. |
| `MONITORING` | Observation and updated evidence | Do not modify a system without a separate implementation order. |
| `RELEASE` | Release preparation | Deployment remains separately gated. |

Initialize canonical JSON with `python3 "$ENGINE" init`; run `validate` after every material update.

## Decide with the owner

- **Grill before anything runs alone.** For every full order and book, after the sweep and before drafting, grill the owner per `grill.md`: one question at a time, your recommendation first, facts looked up and decisions left to the owner, ending only when the owner confirms the shared understanding. That confirmation records the `AUTONOMY` approval, which autopilot, unattended building and auto-merge all require. Mini orders are exempt.
- Interactive is the default. An explicit "use autopilot" opts the named order or book into the researched decision procedure in `research.md` once the grill is done; autopilot decides only what the grill left open. Apply it on every execution surface and on resume.
- Ask only questions that change scope, permissions, architecture, acceptance, cost, risk or an external action. **Ask one question at a time, in order, and wait for each answer.** Persist the full ordered list in the order so nothing gets left behind. The owner supplies answers so you can build: never hand the owner a list of questions to work through, and never ask what the repository, docs or config already answer.
- Per question, persist the exact decision, why it matters, the recommended choice, concrete options with consequences, and the work it blocks. Do not block independent safe work on an unrelated decision.
- During an active run, check existing package dependencies per `research.md`; recompile changed order dependencies per `book.md`.

## Authority

Implementation authority covers ordinary, safe, in-scope editing and testing only. Apart from the project's opt-in auto-merge rule (`auto-merge.md`), which applies only when the project's `AGENTS.md` turns it on, it never covers deployment, production-data migration, credential changes, spending, external communication, merges, deletion, installation or replacement. Run `python3 "$ENGINE" check-action` and fail closed until an explicit approval is recorded with `record-approval`. Autonomy is gated too: `AUTONOMY` is recorded only after the grill (`grill.md`); without it, autopilot, unattended building and auto-merge do not run. An unattended run also needs a validated run charter (`unattended-runs.md`). Preserve dirty repositories and unrelated changes. Never record secrets; the engine rejects credential-like content.

Two regulated-data rules stay inline because they are the highest risk (the rest are in `regulated-data.md`):

- **Real client data never enters a coding assistant, chat model or probe prompt.** That includes you: do not open, print, paste, query into your context or commit real client records. Development and tests use committed synthetic fixtures. If a task seems to need real data, stop and ask.
- **Live approval, always:** sending real client or pilot data to any external model, API or vendor not on the project's confirmed sub-processor list; running any process against real client data outside production; changing a masking or confidentiality control named in the pack; granting repository access to anyone.

## Evidence and completion

Record evidence as `LOCAL`, `CI`, `PREVIEW`, `STAGING`, `LIVE`, `BLOCKED` or `UNVERIFIED`; lower-environment evidence never satisfies a higher environment. `COMPLETE` requires passing evidence for every mandatory criterion at its required environment. Otherwise use `BLOCKED`, `INCOMPLETE` or `APPROVED_EXCEPTION` honestly; an owner-approved exception is never a pass. For applications and dashboards, inventory every affected route, screen, control, form, API operation, persistence path, permission rule, empty state, error state and recovery path (`acceptance-and-workflow-audit.md`). A visible button, mock, preview, parse-only upload or local-state change never counts as a persistent workflow.

## Staffing: few experts, not many generalists

- **One agent** does the order by default, loading the skills and references the work calls for on their triggers.
- **A second session only for independence:** lane R, and lane S where triggered, run in a fresh session that never saw the writer's context (`quality-lanes.md`).
- **Parallel sessions only for tracks a book plan marks ∥** (`book.md`), each with its own orders and work locations. Never two agents on one role or one set of files.
- Every added agent is ask-first and is recorded in the envelope: its role, the skills it loads, its work locations and why one agent was not enough.
- An orchestrator that runs this method should enforce the same shape: fixed roles (implement, code review, security review, CI), one agent each, one order at a time, each role naming the skills it loads.

## Execution surfaces

- **Interactive (CLI, IDE, app):** ask in chat, one question at a time, recommended option first, numbered options so a one-word answer works.
- **Cloud, non-interactive or scheduled:** nobody can answer mid-run. Treat it as unattended (Step 4 fallback). Without `AUTONOMY` approved, do only the sweep and the draft order, persist the grill questions in the order and `work-orders/STATE.md`, and end with the first one. With it and a validated run charter (`unattended-runs.md`), do all safe in-scope work, persist every open question, open or update a **draft** PR, and end with the single next question for the owner. Silence is never approval.
- **Sandbox and approval modes are a floor, not a grant.** A permissive sandbox does not authorize any gated action; only the owner's explicit yes recorded with `record-approval` does.

## Gotchas this skill exists to prevent

- Green CI is not proof. Tests run as a DB superuser hide RLS failures, and a test that never calls product code proves nothing (`hollow-test-guards.md`).
- A control that looks finished but writes nothing is a defect, not a feature (`ui-control-journey.md`).
- Last session's chat is not memory. `work-orders/STATE.md` is: re-check the repository against it before any edit (`continuity.md`).
- Check the live account and project against `work-orders/targets.json` before touching any external system (`targets-and-trackers.md`).
- No order, report or PR claims SOC 2, HIPAA, PCI or any other regulatory compliance. Claim specific controls with specific evidence.

## Work strategically (the leading word of every step)

Tactical work gets the change working today; strategic work leaves the system easier to change tomorrow (Ousterhout's split, as Matt Pocock uses it). Agents are strong at tactics, so the owner's attention goes to strategy: interfaces and boundaries, the domain's own words, architecture. Each step below leads with **Strategy:**, one check that changes what you do at that step. Strategy never licenses scope creep: an improvement beyond the order's fence is proposed as a new order.

## Procedure

**Weigh it first.** **Strategy:** a "one-file" change to a shared interface, schema or domain term is a full order. *Mini work order:* a one-file, low-risk, mechanical change (rename, copy tweak, version bump). State objective, done-check and any assumption in one short block, do it, show the verification output; no file, no questions unless something material surfaces. *Full work order:* everything else with a blast radius beyond one file, and anything touching auth, tenancy, migrations, money movement, external communication, deletion or evidence/cryptographic handling, or tied to a contract, SOW or ticket. If unsure, use the full order. *Book mode:* three or more interdependent orders (a new product, a rebuild, "plan the whole thing"). Read `book.md`: draft every order with no execution, compile `work-orders/PLAN.md` from the dependency graph, get the plan approved as its own checkpoint, then execute in plan order, recompiling when execution disagrees with the plan. Build order is a property of the whole book, not of any single order. *Existing software to finish or take over:* audit it first (`audit-existing.md`); the gap register becomes the book. For an RFP, RFQ, tender or security questionnaire the owner must respond to, also read `rfp.md`; submission is always a hard stop.

1. **Sweep context once, then grill the owner, before drafting.** **Strategy:** collect the project's own design memory (glossary, ADRs, module boundaries, `AGENTS.md`) and use its words; the grill puts interfaces and their owners on the table before any task is written, and keeps that memory current. Read what is available: `AGENTS.md` files along the path, repo layout and the modules the change touches, conventions (types, tests, validation, error handling), any contract, SOW or ticket, prior ADRs, environment and deploy configuration (`.env.example`, CI workflows, `vercel.json`, Supabase migrations). Record findings as pointers in §2 of the order; never ask the owner for something discoverable. Produce the candidate work locations (the two or three directories or modules where the change most plausibly lands) and the relevant permissions for Step 4. Then grill per `grill.md`, in the same session: the sweep answers the facts, the owner answers the decisions, and the owner's confirmation of the shared understanding records `AUTONOMY`. The glossary terms and ADRs the grill settles are written to the repository in the first slice.

2. **Draft the order** from `template.md`, every section filled. **Strategy:** the Objective names the lasting outcome, Scope names each interface or boundary touched, and an interface that changes gets its own acceptance criterion (callers use only the new surface; the old path is removed or deprecated). Heaviest sections: **Objective** (the business outcome and the source it serves, such as "satisfies SOW §3.2"); **Scope & work locations** (concrete paths in play, plus do-not-touch paths); **Tool & permission envelope** (what the order may do, what is ask-first, what is disallowed, the model and effort choice, and the quality lanes it runs, per `quality-lanes.md`; list only deviations from the guardrail defaults); **Acceptance criteria** (testable, each citing its source: "test proves tenant A cannot read tenant B's records", never "make it secure"); **Assumptions & open questions** (every unknown is an assumption with its default, or an open question reserved for answers that change architecture, scope, cost, security, compliance or an irreversible action); **Guardrails** (one line, below). Keep the order short enough to absorb in two minutes.

3. **Apply the guardrails by reference.** **Strategy:** a justified override is design debt: record it with an owner and an exit, never as a footnote. `guardrails.md` applies to every order automatically. Write one line: `Guardrails: pack v<N> applies (work-orders/guardrails.md)` plus only task-specific additions or justified overrides; never paste the pack into the order, PR or chat. Read the project's copy before drafting; if it is missing, copy `references/guardrails.md` to `work-orders/guardrails.md` once and cite that copy. An override of a security default needs a written rationale in the order; hard stops cannot be overridden by an order, only by the owner live. When an order touches a domain contract's domain (screen, brand, tenant, evidence, sub-processor), that contract's items become acceptance criteria for every unit touched; cite the contract by name. Use one method per project: never mix with an older single-order format, and ask before converting existing orders.

4. **Confirm the material items, one question at a time.** **Strategy:** the owner decides interfaces, architecture and domain language; you decide the tactics inside them. Precede the first question with a compact summary (objective, scope in and out, material assumptions). Then, recommended option first, with numbered options pre-filled from the sweep: (1) work location; (2) permissions, meaning the ask-first grants relevant to this task as one list to accept or trim, with the default stated; (3) execution model and effort, only when genuinely variable; (4) go or no-go. Drop any question the sweep or the grill already settled. The invariant is explicit approval of the material items. Fold each answer in with `record-decision` and set the status to `APPROVED`.
   **Unattended fallback, single orders only, and only after the grill.** Without `AUTONOMY` approved, an unattended run stops after the draft order with the grill questions persisted. With it, if no owner is present or likely to respond (cloud task, scheduled run, owner stepped away, a prior question unanswered), skip the remaining questions: record the defaults you would have offered in the envelope, note "Proceeding under stated assumptions (unattended)", record each with `record-decision --decided-by "unattended default"`, advance to `APPROVED` and continue. Hard stops and stop conditions still wait for a human: do all safe preparatory work, set `BLOCKED` with exactly what decision is needed, and stop. This never extends to book-mode plan approval: an unattended book ends at a Draft plan, and execution begins only on the owner's explicit authorization ("approved", "run phase 1"). Silence never authorizes a build.

5. **Persist before executing.** **Strategy:** `STATE.md`'s next action is the next vertical slice and the design decision it waits on, not a file list. `init` creates the canonical JSON file, the source of truth for every answer, decision, approval, requirement, criterion, evidence item, blocker, exception and completion decision. Generate Markdown only with `render-markdown`. Keep `work-orders/INDEX.md` and `work-orders/STATE.md` current. Once a project has a `work-orders/` directory, continuity (`continuity.md`), target verification and tracker sync (`targets-and-trackers.md`) are mandatory; create or update the matching tracker item here when sync is on.

6. **Execute inside the fence.** **Strategy:** the first slice is the thinnest end-to-end path that proves the design (a tracer bullet); widen after. Inside the fence, leave touched code simpler than you found it; beyond it, propose an order. Set `IN_PROGRESS`; work on a feature branch in small verifiable increments inside the scope fence, work locations and permission envelope. Close each slice with its commit SHA via `update-slice`. Log adjacent work under **Deviations & discoveries** instead of silently expanding scope; a separate work stream becomes a proposed new order. If a hard stop or stop condition trips, follow the blocked procedure and open the decision ticket. Build requests are carried through, not left as a plan: commit, push the feature branch, open a PR with the order summary and evidence table, get checks green and a preview deploy where CI produces one. Merging is a hard stop by default: leave the PR as a draft and ask once "Merge and ship?". Only if the project's `AGENTS.md` turns auto-merge on, apply `auto-merge.md`.

7. **Verify and close with evidence.** **Strategy:** finish with a design check: is the system easier to change than before? Record design debt and follow-up orders in the completion report. Run the verification plan. The standard is evidence, not claims: test output, commands and results, diffs, screenshots; anything not validated is listed as **not validated**. Append the completion report (structure in `template.md`) via the engine: final status, what changed, a criterion-by-criterion evidence table, deviations, unvalidated items, residual risks, actual spend and follow-ups. Cite evidence (test names, exit codes, log tails), not full logs. Run `check-criteria` before `advance --to COMPLETE`. Update the index row, `STATE.md`, the trackers and the PR description. A failed, unvalidated or lower-environment criterion cannot be `COMPLETE`; documenting a gap makes the record honest and never turns it into a pass.
