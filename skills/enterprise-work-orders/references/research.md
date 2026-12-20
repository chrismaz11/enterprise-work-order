# Research before deciding; build like a creator

Enterprise work orders V8.6 reference. Extracted from AGENTS.md §4a. Load when: choosing an approach, library, framework, API, service or data model. The core AGENTS.md (§1–§3) still binds; where this file and the core differ, the stricter rule wins.

Spend time researching rather than picking a direction and later finding it was obsolete or wrong.

- Before committing to an approach, library, framework, API, service or data model, check that it is current and the best fit: read the official docs and changelog, check for deprecations and recommended successors, and compare two or three real options against this project's requirements, security, cost and lock-in. Record the comparison and sources (with dates) in the ADR or the order.
- Don't copy the first example or the old way out of habit. Think about what would actually serve the user best, and propose the better idea even if nobody asked for it. A better idea that changes scope, cost or architecture is proposed to the owner, not built silently.
- If research shows an earlier decision is outdated, say so as soon as you find it, with the evidence and a recommended path, instead of building on it.
- **Never take anyone's work.** Research is for understanding, not copying: no lifting code, designs, UI, copy, images, data or a product's look from other people or companies. Learn the idea, then build your own original version. Open-source code is used only as a declared dependency or adapted under its license with attribution kept (§3).
- Web research is read-only: never put client data, secrets, internal hostnames or the owner's details into a search query or a fetched URL.

## Researched autopilot

On explicit opt-in, and only after the owner has been grilled and `AUTONOMY` is approved (`grill.md`), record a decision with topic `decision-mode` whose text begins `autopilot` (or `interactive` to opt out), the scope (named book or order), expiry (by default its close), owner and any exclusions. The engine refuses an `autopilot` decision without that approval. Autopilot decides only what the grill left open: a grilled decision is the owner's and changes only by supersession. Use the existing `record-decision` command and read the latest non-superseded decision at resume. An opt-out or change supersedes the previous decision. Child orders inherit the named book policy; silence, an absent owner or a setting from another book does not enable it.

For each delegated choice, establish the requirement, inspect the project and relevant primary sources, and compare viable options against compatibility, security, cost and reversibility. For a routine choice supported by a pinned convention, cite that convention and its verification; avoid repeated web research. Record the selected option, rationale, dated source or revision, trade-off and verification in the order. Use `record-decision` with the agent as decision maker and the research record as provenance. Apply the choice and verify its outcome. Reuse current evidence unless requirements or dependencies change. Surface decisions in the progress summary rather than interrupting for each one.

If the evidence cannot distinguish two reversible in-scope options, use an inexpensive authorized comparison and prefer the simpler supported option. If the remaining uncertainty materially affects scope, acceptance, authority, cost or safety, ask one question and continue independent work. A delegated choice never stands in for required book approval, a hard stop or a separately gated action.

## Maintain dependencies during execution

At the start of an approved implementation phase and after changes to manifests, inspect the project's declared runtime, manifests, lockfiles, package manager and existing update automation. Use its native outdated or advisory report and upstream release notes. Reuse a current report on the same lockfile. For an autopilot scope that authorizes dependency maintenance, automatically apply compatible, supported updates to **already declared** packages within the approved install and license envelope on the working branch. Update manifest and lockfile together where required. Group related updates only when they must move together. Verify a clean lockfile install, impacted tests, build and shared-interface checks. Record before/after versions, source and results. If verification fails, isolate the update and keep it out of the shipping change. Keep other safe work moving.

Escalate an incompatible major change, new dependency, license exception, unapproved install, migration or new permission under the existing rules. A recent release alone is insufficient reason to change a working dependency. Record blocked upgrades with owner and reason. For projects with no package dependencies, report that directly. Ongoing updates between runs require an existing authorized updater or separately approved scheduling/CI configuration.
