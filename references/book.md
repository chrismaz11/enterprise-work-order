# Book mode — compile the whole build before executing any of it

A book is the complete set of draft work orders for a product or initiative, plus a compiled plan derived from them. The reason to write the book first: sequencing decisions made per-order are guesses; sequencing decisions made from the compiled graph are measurements. This file defines the four book steps. Everything else — guardrails, envelopes, evidence standards — is inherited from SKILL.md and applies book-wide.

## B1 — Decompose into draft orders (no execution)

Sweep the intent sources exactly as in Step 1 of the skill: product brief, contracts/SOWs, tickets, any existing constraints. Then split the intent into orders, one per coherent deliverable, each written on the standard template with **Status: Draft** and the **Dependencies** section filled (depends-on / enables / shares).

### Product discovery for new products and major rebuilds

Before splitting a vague brief into features, identify who uses, administers, supports and operates the product. Walk each applicable role from its trigger to its intended outcome. Include first use, routine use, handoffs, denied access, interrupted work and recovery. Consider accessibility, data lifecycle, integrations and service restoration where relevant. Use these prompts to discover needs. Record the source of each obligation and distinguish a proposed capability from a confirmed requirement. Mark a non-applicable area with a reason. Ask the owner only about material choices the sources cannot settle.

Give each journey a stable ID in the plan. Map it to the responsible orders across UI, service, persistence and operations as applicable, and specify an observable outcome and evidence environment. For existing software, link the verified entry points and affected code or configuration at the inspected revision. For new software, label design locations as proposed and replace them with verified references during execution. A sketch for later phases may defer design detail, but must still identify who owns the outcome.

If SOC 2 readiness is requested, agree on scoped systems, applicable criteria and controls with the owner. Include organizational controls. Record who operates each control, when it runs, the coverage period and where evidence is expected. At handoff, have the reviewer inspect the actual dated artifact under existing access rules. Link its authorized reference and record the reviewer's name, review date and conclusion. For example, a completed quarterly access review can support its covered quarter. The ticket queue alone identifies only a possible evidence source. Assign every missing artifact, incomplete period or failed control a gap owner, corrective action and due date. Report control evidence separately from software release readiness. An auditor provides the audit opinion.

Decomposition rules that matter:

- **An implicit need mentioned inside two or more orders is its own order.** If audit logging, RBAC, tenancy, or a data model shows up as a casual assumption in several feature orders, extract it — that is shared infrastructure, and duplicating it inside features is how three slightly-different audit trails get built.
- **Progressive elaboration.** Orders in the first phase get full acceptance criteria now; later-phase orders may carry sketch-level criteria with a note that they are refined at execution time. Detail invested in orders that a re-compile may reshape is detail wasted.
- **No code.** B1 and B2 produce planning artifacts only — the book, the index, the plan. Writing implementation during decomposition defeats the entire point of compiling before building.

Persist every draft to `work-orders/` and row it in `INDEX.md` as usual.

## B2 — Compile the plan

Read the whole book and derive `work-orders/PLAN.md` from it. The compile has five jobs, in order:

1. **Graph.** Build the dependency table (order → depends-on → enables). Rank orders by how many others depend on them, directly and transitively — this ranking is "the inside." The top of it gets built first regardless of how peripheral it looked in the brief.
2. **Extraction check.** Confirm every shared component found in B1 became its own order sequenced before its dependents; extract any the decomposition missed.
3. **Contradiction register.** Compare orders pairwise where they touch the same data, component, or policy. Conflicting assumptions (one order needs records immutable, another lets users edit them; one assumes shared views, another requires strict tenant isolation) are logged as conflicts with the clashing order ids and clause sources. A contradiction is an **open question for the user, not something to resolve silently** — the resolution changes at least one order's scope, and guessing wrong here is the most expensive guess in the book. Unattended: pick nothing; mark the affected orders Blocked-on-conflict and sequence unaffected work first.
4. **Sequence.** Start from topological order of the graph, then apply overrides in this priority: (a) **hard external deadlines** — a contract date pulls its chain forward and the plan shows the pull; (b) **risk-first** — the order with the largest unknown that could invalidate the plan runs as early as its dependencies allow, because a plan-breaking discovery is cheapest before the plan has been built on; (c) **walking skeleton** — prefer reaching one thin end-to-end thread early over completing any single layer, so integration risk surfaces in phase one instead of phase last. State which override moved what, and why.
5. **Tracks and gates.** Group the sequence into phases; mark which orders within a phase are independent and can run in parallel; define the gate for each phase — the demonstrable condition (tests green on X, thread Y works end-to-end, conflict Z resolved) required to enter the next.

For each shared interface affected by the book, identify its contract and revision, the producer and consumer orders, and their code or configuration entry points. Carry proposed locations forward until verified in the implementation. When the contract changes, identify affected consumers, update their orders and rerun a check that crosses the changed boundary. Record the tested producer and consumer revisions, the observed behavior and the evidence link. If an independently deployed consumer still uses the prior contract, exercise that supported version too. Record any unverified consumer as a gap against its owning order.

Render the order dependencies and shared-interface map in the plan as a Mermaid flowchart derived from the same tables. Use labeled producer → interface → consumer edges, link the relevant orders and tests alongside it, and distinguish proposed edges from verified ones. Regenerate the diagram when the graph changes. Before continuing affected orders, check for cycles, missing prerequisites and interfaces awaiting verification. The tables remain readable in viewers without diagram support.

## B3 — Approve the plan

The compiled plan is its own checkpoint, and the highest-leverage one in the whole method: a wrong sequence is the one defect per-order quality cannot fix. Present it with the confirmation pattern from Step 4 of the skill — compact summary, then one question at a time with numbered options where a real choice exists (contested sequencing, conflict resolutions, phase-one scope), full PLAN.md persisted and linked rather than re-printed into chat.

For new products and major rebuilds, initialize the final canonical order with `init --product-acceptance` and follow the product acceptance commands in `canonical-state-and-lifecycle.md`. Make every mandatory journey an acceptance criterion with its stable journey ID and required environment. Derive the plan’s journey table from these criteria and the contributing orders. Review the journey table with the owner. Each in-scope journey needs an order, an acceptance outcome and a planned evidence environment. Resolve omissions or show the affected phase as blocked. Summarize new proposals and scope exclusions so approval has a clear meaning. Baseline the IDs, scope and environments at approval. During a recompile, retain the history of each removed, deferred or weakened criterion and require an explicit owner decision for that change.

**Plan approval is never defaulted.** The skill's unattended fallback applies to single orders only — it does not extend here. If no user is present, the book ends at a Draft plan, however long the silence lasts; conflict resolutions are likewise never defaulted. Execution of a book begins only when the user explicitly authorizes it ("approved", "run phase 1"). A user who asked for a plan has authorized a plan — silence never upgrades that into a build.

## B4 — Execute in plan order, re-compile on disagreement

Execute orders through the normal single-order lifecycle (confirm → fence → evidence → completion report), consuming them in plan order. After each completion report, check its **Deviations & discoveries** against the plan. A material discovery — a dependency that was not in the graph, a shared component surfacing late, an estimate that was off by a phase — triggers a **re-compile**: update the graph, re-derive the sequence, and log what changed in the plan's change log. A plan that never changes after contact with reality is not a plan; it is a hope with formatting. Plan changes are visible and dated, never silent.

### Whole-product rehearsal before handoff

For new products and major rebuilds, use the final acceptance order to rehearse the integrated candidate. At that revision, exercise the accepted journeys through the actual entry points, roles and service boundaries at their required environments. Verify durable outcomes after reload or restart where relevant. Include applicable cross-role handoffs, failure recovery and operator workflows. Use synthetic data and existing permissions. Record the journey ID, revision, environment, observed outcome and evidence link. Reuse existing end-to-end evidence when it already exercises that journey on the same candidate at the required environment.

Record results against the corresponding criterion in the final acceptance order. Run the engine’s `check-criteria` on that order and compare the evidence back to the approved journey table, including any scope changes. Inspect the evidence itself for revision, roles, handoffs and actual end state. Use the product acceptance gate: the latest result for each approved journey must match its environment and selected candidate. Preserve earlier observations for audit. After a repair, capture the new revision and rerun affected journeys; document why any reused evidence applies to the exact candidate. A set of passing component tests cannot close a missing journey. If a journey fails, record the first broken handoff and owning order, repair under the existing authority, and rerun the affected journeys. Carry missing environments, deferred controls and exceptions explicitly into the handoff. Do not claim whole-product readiness with an unmet mandatory journey. Reaching this gate does not grant deployment or production-data access.

## PLAN.md template

```markdown
# Build plan — <product/initiative>

| Field | Value |
|---|---|
| Status | Draft → Explicitly approved → In progress |
| Compiled | <YYYY-MM-DD> (v<N>) |
| Book | <N> orders (WO-… … WO-…) |
| Sources | <brief, SOW §, tickets> |
| Guardrails | pack v<N> applies book-wide |

## Product journeys (new product or major rebuild)
| ID | Role, trigger and outcome | Source or proposal | Orders and boundaries | Required environment | Rehearsal evidence or gap |
|---|---|---|---|---|---|

## Dependency graph
| Order | Depends on | Enables | Depended on by (direct/transitive) |
|---|---|---|---|

**The inside (build-first ranking):** <top orders by transitive dependents, with counts>

## Shared infrastructure (extracted)
<components promoted to their own orders, and which orders share them>

## Shared interfaces (when affected)
| Contract and revision | Producer order and entry point | Consumer orders and entry points | Change and affected journeys | Tested revisions, observed result and evidence or gap |
|---|---|---|---|---|

## SOC 2 control evidence (when requested)
| System, criterion and control | Control owner and frequency | Coverage period and expected source | Actual dated artifact reference | Reviewer, date and conclusion | Gap, corrective action, owner and due date |
|---|---|---|---|---|---|

## Contradiction register
| # | Orders | Conflict | Source clauses | Status |
|---|---|---|---|---|
| X1 | WO-a vs WO-b | <the clash> | <where each side comes from> | Open — needs user / Resolved: <how> |

## Sequence
| Phase | Orders (∥ = parallel track) | Why this order | Gate to next phase |
|---|---|---|---|

**Overrides applied:** <deadline pulls, risk-first moves, walking-skeleton choices — each with rationale>

## Change log
| Date | Trigger | What changed |
|---|---|---|
```
