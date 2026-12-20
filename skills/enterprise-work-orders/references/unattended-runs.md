# Unattended runs: a charter, or no run

Enterprise work orders V8.8 reference. Load when: any run without the owner present (scheduled, cloud, overnight, "keep going while I'm away") or autopilot. The core AGENTS.md (§1–§3) still binds; where this file and the core differ, the stricter rule wins.

An unattended run is allowed only with both: the owner's recorded `AUTONOMY` approval (after the grill, `grill.md`) **and** a valid run charter. No charter, no run. Silence never authorizes anything.

## The charter (JSON, one per run)

| Field | Meaning |
|---|---|
| `order`, `run_id` | the order this run serves and a unique run name |
| `autonomy_approval_id` | the id of the recorded `AUTONOMY` approval (by convention `grill-<order id>`) |
| `window.max_wall_clock_minutes` | hard time limit, 1 to 1440 |
| `budget` | `max_spend_usd` (0 = no spend), `max_prs`, `max_commits` |
| `allowed_actions` | an allowlist: `read_repo`, `edit_files`, `run_tests`, `run_builds`, `create_branch`, `commit`, `push_feature_branch`, `open_draft_pr`, `update_draft_pr`, `write_work_order_files`, `read_only_web_research`. Gated actions can never appear |
| `stop_conditions` | at least three situations that end the run |
| `checkpoints` | `state_file` and `interval_minutes`: where progress is written, and how often |
| `report` | where and when the run reports |
| `kill_switch` | how the owner stops it from anywhere |
| `data_boundary` | what data may be in context (synthetic fixtures only for client work) |

Validate: `python3 "$ENGINE" validate-charter --charter <file> --state <order state> --output <findings.json>`. It exits 1 on any CRITICAL finding, including a missing or mismatched `AUTONOMY` approval. Run it at the start and again if anything in the charter changes. An example is in `fixtures/run-charter.json`.

## Principles

- **Least agency.** Give the run only the actions this order needs, for this window. A bigger charter is a new approval, not an edit.
- **Never the whole trap.** If the run reads untrusted content (web pages, email, carrier or client documents) and can reach private data, it must have no way to send anything out. Drafts, never sends.
- **Merging, deploying, migrations, spending, credentials and external messages stay hard stops.** The only exception is a project that turned auto-merge on and passes every gate in `auto-merge.md`.
- **One agent per order,** on a feature branch, opening a draft PR. Never two writers on the same files.
- **Scoped credentials only,** no secrets in context, nothing that outlives the run.

## During the run

1. Write a checkpoint to the state file at every interval: last slice and commit, what runs now, what is next, spend so far.
2. Check the kill switch between steps. Stop on any stop condition, at 80 percent of the window or a budget, or when the same command fails twice the same way.
3. On stopping: finish safe preparation, set the order `BLOCKED` with the exact decision needed, write the single next question, end.

## The morning report (required, written even if the run was cut short)

What changed (commits, branches, the draft PR); evidence with its environment; what is **not validated**; what was skipped and why; spend against budget; every stop condition that fired; the one next question. A report that omits what failed is a defect.

## After

The owner reviews. The charter ends with the run. Another run needs a new `run_id` and, if anything widened, a new approval.

## Basis (read 2026-12-20)

- OWASP guidance for agentic applications (December 2025): least agency and observability.
- Simon Willison: private data, untrusted content and an outbound path together are the dangerous combination.
- DORA's 2025 research: AI raises delivery speed but also instability, so limits and review stay.
