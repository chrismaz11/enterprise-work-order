# Enterprise Work Orders

A skill for AI coding agents (Claude Code, Codex and others) that turns requests into **auditable work orders** before turning them into code: scoped, authorized, built in verifiable increments, and closed only on evidence.

It exists because agent builds kept "passing" while the product was hollow: green test suites that ran as a database admin, buttons that did nothing, and readiness claimed from a local run. This skill makes those outcomes fail.

## What you get

- **Three weights of work.** *Mini* orders for one-file changes, *full* orders for anything with a blast radius, and *book mode* for a whole product, where every order is drafted and the build sequence is compiled from the dependency graph before any code is written.
- **A deterministic engine** (`scripts/work_order.py`, Python 3 standard library only). Canonical JSON state per order, a strict lifecycle state machine, evidence by environment (`LOCAL` < `CI` < `PREVIEW` < `STAGING` < `LIVE`), fail-closed checks on gated actions, and rejection of credential-shaped content.
- **Hard stops that need a live human yes.** These cover production, spending, deletion, external messages, credentials and publishing. No sandbox setting or earlier note counts as approval.
- **Quality lanes:** T (tests first), A (design/ADR), D (debug), U (works as it looks), R (independent review), S (security), V (verify), O (ship and run) and E (AI behavior). They come with hollow-test guards and a "real, not mock" UI audit.
- **Continuity across sessions** (`work-orders/STATE.md`), verification that the session is pointed at the right account (`targets.json`), and optional sync to an issue tracker.
- **RFP mode** for responding to RFPs and security questionnaires, with a compliance matrix and an honesty gate.
- **Audit mode for existing software.** A read-only review produces a gap register (`check-gap-register` validates it); fixes become orders that cite the gaps they close.
- **Unattended runs on a leash.** A run charter (allowlisted actions, time and budget limits, stop conditions, a kill switch) is validated with `validate-charter` and needs the owner's recorded approval first.

## Install

**Claude Code (plugin, recommended):**

```
/plugin marketplace add chrismaz11/enterprise-work-order
/plugin install enterprise-work-orders@lake-view-labs
```

**Any agent that supports the Agent Skills format (one command):**

```bash
npx skills add chrismaz11/enterprise-work-order
```

**Manual:** copy `skills/enterprise-work-orders/` to `.claude/skills/enterprise-work-orders/` (Claude Code), `.agents/skills/enterprise-work-orders/` (Codex), or the matching user-level folder. For the Claude apps, download `enterprise-work-orders.skill` from the latest release and upload it as a skill.

**Then, in each repository:** copy `skills/enterprise-work-orders/templates/AGENTS.md` to the repository root (Claude Code: also add a `CLAUDE.md` containing `@AGENTS.md`). Optional: copy `templates/AGENTS.local.md.example` to `AGENTS.local.md` for project-specific targets and commands.

## Quick start

```bash
ENGINE=<path to the installed skill>/scripts/work_order.py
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

## What it runs, sends and stores

- **Runs:** one local script, `skills/enterprise-work-orders/scripts/work_order.py`, using the Python 3 standard library only, when the agent invokes it. No hooks, no MCP servers, no background processes, no package installs.
- **Sends:** nothing. The plugin makes no network calls and has no telemetry.
- **Stores:** work-order state and reports as files in your repository under `work-orders/`. It never stores secrets; the engine refuses credential-shaped values.
- **Changes Claude's permissions:** no. The skill tells the agent to ask before gated actions (merge, deploy, spend, delete, send, credentials) and to record your answer.

## Tests

```bash
cd skills/enterprise-work-orders
python3 -m unittest discover -s tests -p 'test_*.py'
python3 tests/forward_test.py --artifacts /tmp/ewo-forward
```

## Limits

- The engine checks records; it cannot see your app. Evidence is only as good as the commands behind it, which is why lanes R and V exist.
- RFP mode has not been through a graded evaluation yet, so treat its first real run as calibration.
- Audit mode, lane E and the run charter are new in V8.8. Their checks are tested, including tests that break the code on purpose and must fail; a first real-world run is calibration.
- Nothing in this skill makes any compliance claim (SOC 2, HIPAA, PCI or other) about software built with it.

## License

Apache-2.0. Copyright 2026 Lake View Labs LLC. See `LICENSE` and `NOTICE`.
