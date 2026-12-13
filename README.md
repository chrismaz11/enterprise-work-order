# Enterprise Work Orders

A skill for AI coding agents (Claude Code, Codex and others) that turns requests into **auditable work orders** before turning them into code: scoped, authorized, built in verifiable increments, and closed only on evidence.

It exists because agent builds kept "passing" while the product was hollow: green test suites that ran as a database admin, buttons that did nothing, and readiness claimed from a local run. This skill makes those outcomes fail.

## What you get

- **Three weights of work.** *Mini* orders for one-file changes, *full* orders for anything with a blast radius, and *book mode* for a whole product, where every order is drafted and the build sequence is compiled from the dependency graph before any code is written.
- **A deterministic engine** (`scripts/work_order.py`, Python 3 standard library only). Canonical JSON state per order, a strict lifecycle state machine, evidence by environment (`LOCAL` < `CI` < `PREVIEW` < `STAGING` < `LIVE`), fail-closed checks on gated actions, and rejection of credential-shaped content.
- **Hard stops that need a live human yes.** These cover production, spending, deletion, external messages, credentials and publishing. No sandbox setting or earlier note counts as approval.
- **Quality lanes:** T (tests first), A (design/ADR), D (debug), U (works as it looks), R (independent review), S (security), V (verify) and O (ship and run). They come with hollow-test guards and a "real, not mock" UI audit.
- **Continuity across sessions** (`work-orders/STATE.md`), verification that the session is pointed at the right account (`targets.json`), and optional sync to an issue tracker.
- **RFP mode** for responding to RFPs and security questionnaires, with a compliance matrix and an honesty gate.

## Install

**One command (any agent that supports the Agent Skills format):**

```bash
npx skills add chrismaz11/enterprise-work-order
```

Then copy `templates/AGENTS.md` to your repository root.

**Manual install:**

**Claude Code (per project):** copy this folder to `.claude/skills/enterprise-work-orders/`. Then copy `templates/AGENTS.md` to the repository root, and add a `CLAUDE.md` containing `@AGENTS.md`.

**Claude Code (all projects):** copy this folder to `~/.claude/skills/enterprise-work-orders/`.

**Codex:** copy this folder to `.agents/skills/enterprise-work-orders/` (or `~/.agents/skills/`), and `templates/AGENTS.md` to the repository root (or `~/.codex/AGENTS.md`).

**Claude apps:** zip the folder and upload it as a skill.

Optional: copy `templates/AGENTS.local.md.example` to `AGENTS.local.md` for project-specific targets and commands.

## Quick start

```bash
ENGINE=.claude/skills/enterprise-work-orders/scripts/work_order.py
python3 "$ENGINE" init --state work-orders/WO-2026-01-01-example.json \
  --id WO-2026-01-01-example --title "Example" \
  --objective "Add tenant-scoped export" --mode IMPLEMENTATION --repository .
python3 "$ENGINE" validate --state work-orders/WO-2026-01-01-example.json
python3 "$ENGINE" --help
```

Then ask your agent to "plan this as a work order" or "plan the whole build" (book mode).

## Defaults you should know

| Setting | Default | Where to change |
|---|---|---|
| Merging and deploying | Hard stop: draft PR + "Merge and ship?" | Opt in to auto-merge with a dated line in your `AGENTS.md` (`references/auto-merge.md`) |
| Attribution line / ownership notice | `none` | `work-orders/guardrails.md` brand contract |
| Tracker sync | Off | Record a decision and list the tracker in `work-orders/targets.json` |
| House code style | Not imposed | Opt in per repo with a `STYLE.md` |
| Dependency licenses | MIT, Apache-2.0, BSD, ISC allowed; copyleft ask-first | `work-orders/guardrails.md` |

## Tests

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
python3 tests/forward_test.py --artifacts /tmp/ewo-forward
```

## Limits

- The engine checks records; it cannot see your app. Evidence is only as good as the commands behind it, which is why lanes R and V exist.
- RFP mode has not been through a graded evaluation yet, so treat its first real run as calibration.
- Nothing in this skill makes any compliance claim (SOC 2, HIPAA, PCI or other) about software built with it.

## License

Apache-2.0. Copyright 2026 Lake View Labs LLC. See `LICENSE` and `NOTICE`.
