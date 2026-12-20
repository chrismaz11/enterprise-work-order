# Grill the owner before anything runs alone

Enterprise work orders reference. Load when: drafting a full order or a book; before autopilot, unattended building or auto-merge; or the owner says "grill me". The core still binds; where this file and the core differ, the stricter rule wins.

Model: Matt Pocock's `grill-with-docs` skill (aihero.dev). It runs the `grilling` interview inside a codebase and writes what it settles to the project's glossary and ADRs. This is the work-order version: one question at a time (the sequential setting his documentation supports), every answer persisted in the order, docs written as part of the order, and a gate the engine enforces. If the owner has `grill-with-docs` installed they may run it themselves; the rules here win where they differ.

**Why.** An agent running alone carries out what it understood. The grill is where owner and agent reach the same understanding first, while a wrong assumption costs one answer, not a branch of code. Strategy is settled here: interfaces, boundaries, the project's words, who owns what. Tactics are left to the agent afterwards.

## The gate

- `AUTONOMY` is a gated action. Autopilot, unattended building and auto-merge each need it. The engine refuses an `autopilot` `decision-mode` decision until it is approved, and `check-action --action AUTONOMY` fails closed. Unattended building and auto-merge rely on you running that check.
- Record it only after the owner confirms the shared understanding below. Silence, a standing preference, a permissive sandbox or your own judgment never records it.
- Mini orders are exempt: the owner's own one-line request is already the shared understanding.
- No approval, no autonomous step. Autopilot does not start. An unattended run stops after the sweep and the draft order, with the grill questions persisted in the order and `STATE.md`. A PR that passes every check waits as a draft for the owner.

## The interview

1. **Start from the sweep, and read the code yourself.** Anything the repository, docs, config or read-only web research (`research.md`) can answer is looked up, never asked. Do not grill the owner for facts.
2. **Build the decision tree.** Intent and the user it serves; the domain's terms; scope in and out; interfaces and boundaries this creates or changes, and who owns them; data, roles and authority; failure, edge and recovery cases; acceptance and its evidence environment; permissions, cost and risk; what autonomy will and will not cover.
3. **Walk it top-down, one question at a time.** Ask only a question whose prerequisites are settled, then wait; an answer often removes branches. Per question: the decision, why it matters, your recommended answer first, and numbered options with consequences. Your recommendation may argue against how the question was worded.
4. **Challenge the words.** When the owner uses a term that conflicts with the project's glossary, ADRs or code, say so at once and ask which word is right. One word per concept.
5. **Decisions are the owner's.** Never answer your own decision; a run that fills in its own answers has skipped the grill. If the owner says "your call", record it as delegated, with your reasoning, and list it in the summary so it stays visible.
6. **Persist as you go.** `record-decision --topic "grill: <subject>" --decided-by owner` per answer, with the owner's message as provenance. The full ordered question list stays in the order so nothing is left behind.

## Write the project's memory

- **Glossary.** When a term resolves, stage it for the project's glossary: `GLOSSARY.md` at the repository root, or the glossary the repository already uses (with a `GLOSSARY-MAP.md` at the root, the relevant context's glossary). The project's words with tight definitions, nothing else: no implementation detail, no spec prose, no running record of answers. Answers are decisions and stay in the order; a glossary that collects them becomes a second, stale spec.
- **ADRs.** Stage an ADR (`docs/adr/NNNN-slug.md`, or the repository's ADR folder) only when a decision is hard to reverse, surprising without context and a real trade-off, all three. Most decisions are not ADRs.
- Create files lazily, only when there is something to write. Existing conventions win.
- **Stage, then write.** The order is not yet approved and the repository may be dirty, so the grill holds each term and ADR in the `grill-summary`, and the order writes them in its first slice on the feature branch; that is an acceptance criterion of the order. (`grill-with-docs` writes at once; this is the one place this file departs from it.) A docs-only order may write them as it goes.

## Closing: shared understanding, then the grant

When no unanswered branch remains, write the shared understanding in about ten lines: objective, scope in and out, interfaces and who owns them, decisions made, the glossary terms and ADRs staged, known risks, and exactly what autonomy covers and excludes (autopilot, unattended running, auto-merge, dependency upkeep). Re-read it against the owner's answers, because most decisions never reach the glossary or an ADR. Ask the owner to confirm it. The grill ends when the owner says the understanding is shared, not when you run out of questions.

On a yes, record the summary as a `grill-summary` decision, then `record-approval --action AUTONOMY --approver <owner> --approval-id grill-<order id>`. Exclusions the owner names live in the summary; `auto-merge.md` and `research.md` read them.

## After the grill

- A later finding that changes scope, acceptance, interfaces, authority, cost or risk reopens the grill for that change: ask one question, supersede the affected decision, re-confirm, and record a fresh approval id. Autonomous steps on the affected work stop until then.
- On resume, compare the order with the `grill-summary`. If they have diverged, re-grill the difference before continuing.
- Book mode: grill once at book level before decomposing; record the same approval on each order's state when it is initialized; re-grill when a re-compile changes the plan's scope. Plan approval (`book.md`, B3) remains its own checkpoint.
- Draft the order in the same session as the grill: the conversation is the context the order needs.
