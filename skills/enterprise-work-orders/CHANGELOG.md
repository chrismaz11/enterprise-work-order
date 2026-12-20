# Changelog

## V8.8 — unreleased
- **Audit mode for existing software** (`references/audit-existing.md`). A read-only `REVIEW` order produces a gap register: evidence and environment per gap, a declared coverage, fix evidence required to close a gap. New command `check-gap-register`; synthetic example in `fixtures/gap-register.json`.
- **Lane E, AI behavior** (`references/ai-evals.md`): error analysis on realistic traces, a golden set, one check per failure kind, thresholds set before running, before and after runs with spread, safety cases (prompt injection, cross-tenant leakage, staged actions). Added to the lane table and the core template.
- **Run charter for unattended runs** (`references/unattended-runs.md`). New command `validate-charter` fails closed: allowlisted actions only (gated actions can never appear), a time limit, budget, at least three stop conditions, checkpoints, a report and a kill switch; with `--state` it checks the recorded `AUTONOMY` approval and its id. Example in `fixtures/run-charter.json`.
- Core template (`templates/AGENTS.md`) and SKILL.md carry the new triggers. 12 new tests, each paired with a deliberate-break check that turns it red. The skill stays project-neutral: registers and charters live in the project.

## V8.7 — unreleased
- Grill gate (owner, 2026-12-20): before anything runs alone, the owner is grilled one question at a time, with a recommended answer for each, facts looked up and decisions left to the owner, and a confirmed shared understanding at the end. New `references/grill.md`, modeled on Matt Pocock's `grill-with-docs` skill (aihero.dev; it delegates to `grilling` for the interview and `domain-modeling` for the writing), with the sequential setting his documentation supports. Terms resolved in the grill are staged for the project's glossary and only decisions that are hard to reverse, surprising and a real trade-off become ADRs; both are written in the order's first slice, not at once as `grill-with-docs` does, because the order is not yet approved during the grill. New gated action `AUTONOMY` in the engine: `record-decision` refuses a `decision-mode` decision beginning `autopilot` until it is approved, and `check-action` fails closed. Auto-merge and unattended building depend on running that check (procedural, not engine-enforced). An unattended run without `AUTONOMY` now stops after the draft order with the grill questions persisted, instead of building under stated assumptions. Mini orders are exempt. 3 engine tests added (31 total).
- Strategy leading word (owner, 2026-12-20): SKILL.md now defines working strategically (Ousterhout's tactical-versus-strategic split, as Matt Pocock uses it) and leads every procedure step with a one-line **Strategy:** check. The owner's word is "strategy"; Matt's published term is "strategic programming".
- SKILL.md restructured to the core procedure (115 lines and about 2,400 words, down from 244 lines and about 5,750). Frontmatter and routing unchanged; no rule removed. V8.1 regulated-data rules moved to `references/regulated-data.md` (the AI-tool data boundary and the extra live-approval hard stops also stay inline); V8.2 target verification and tracker sync moved to `references/targets-and-trackers.md`; V8.4 lane details merged into `quality-lanes.md`; the lane table, hollow-test guards and Control & Journey text that duplicated `references/` were removed from SKILL.md. Added a load-on-trigger table and a short gotchas list.
- Historical rationale for the V8.4 quality lanes (moved out of SKILL.md): one build had 421 green tests yet only 68 of 217 required checks were proven, tests ran as a database admin so row security blocked every real write, and the live app had a sign-in page and an empty home. Another product's screens looked finished but buttons did not do what they showed.
- Open item: `references/guardrails.md` (pack v6) does not contain the full Tenant, Evidence and Sub-processor domain contracts that V8.1 says the project pack carries.
- The core template (`templates/AGENTS.md`) carries the grill rule (a §0 table row and a §2 bullet). The `AUTONOMY` check sits in `references/auto-merge.md` gate item 3, which applies only when a project turns auto-merge on.

## V8.6 — public edition (2026-12-13)
First public release under Apache-2.0.

- **Agent-neutral.** Works with Claude Code, Codex and any agent that reads `SKILL.md` and `AGENTS.md`; install paths are no longer fixed to `.agents/skills/`.
- **Self-contained.** Ships the always-on core as `templates/AGENTS.md` and a project overlay as `templates/AGENTS.local.md.example`.
- **Auto-merge is opt-in.** Default is a draft PR and one "Merge and ship?" question. The owner turns auto-merge on with a dated line in the project's own `AGENTS.md` (`references/auto-merge.md`).
- **Generic workflow audit.** `audit-workflow` no longer hard-codes product workflows; required workflows and the properties they must prove are declared in the inventory (`required_workflows`). It warns when none are declared.
- **Brand contract.** Branding is still a setting, never code; the attribution line and ownership notice are optional pack settings (`none` by default).
- **Trackers and targets** are generic (any issue tracker; any source host, hosting, database or vendor), and tracker sync is opt-in per project.
- Removed the project-specific house-style spec; the style contract remains as an opt-in slot.
- Agent staffing rule: few expert agents, not many generalists. One agent per order by default; a second session only for lane R/S independence or parallel book tracks.
- Product acceptance gate: approved journey baseline, revision-specific evidence, first-use usability observations, shared-interface verification, and SOC 2 operating-evidence gaps reported separately from release readiness.
- Book-to-acceptance traceability: product books trace discovery through approved journeys to a canonical integrated acceptance order.

## V8.5 — 2026-11-24
- AGENTS.md split into an always-on core plus on-demand references (progressive disclosure).
- References: work-orders.md, quality-lanes.md, hollow-test-guards.md, ui-control-journey.md, research.md, continuity.md, auto-merge.md.
- Lane R isolation (diff + criteria + test output only); load-on-trigger and cite-by-version; project specifics stay repo-local.
