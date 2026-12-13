# Changelog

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
