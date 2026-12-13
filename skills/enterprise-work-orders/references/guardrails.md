# Standing guardrails — pack v6

This pack applies to **every** work order automatically. Orders cite it by version (`Guardrails: pack v6 applies`) and list only task-specific additions or justified overrides — never a re-paste. To tune your defaults, edit the project copy (`work-orders/guardrails.md`) once and bump the version line; every future order inherits the change and records which version it ran under.

Version history: v1 — hard stops, security defaults, process defaults. v2 (2026-08-18) — domain contracts (screen contract). v3 (2026-08-18) — IP & copyright defaults, contract bindings, cost defaults, open-sourcing/relicensing hard stop. v4 (2026-08-18) — style contract. v5 (2026-08-19) — external-review fixes: style contract made opt-in/project-local; contract bindings entity-scoped with proposed-vs-confirmed rows and empty starter register; Done semantics tightened (all mandatory criteria pass, exceptions user-approved); unattended fallback scoped to single orders (never plan approval); capability-driven confirmation form; effort-class and actual-spend fields added to template. v6 (2026-11-22) — brand contract (branding is a setting; optional attribution line); opt-in auto-merge rule; read-only web research allowed. Public edition (V8.6) removes the project-specific house-style spec; the style contract remains as an opt-in slot.

## Hard stops — require live human approval, always

No work order, attended or unattended, may cross these without the user saying yes at the moment it comes up:

- Production changes: deploys, prod configuration, prod data. Exception, only where the project's `AGENTS.md` turns it on: the auto-merge rule (`references/auto-merge.md`) lets a PR that passes every listed check be merged and deployed by `main`'s normal pipeline without a live yes.
- Spending money or creating paid resources
- Destructive or irreversible operations: data deletion, dropping tables, force-push, history rewrites
- External communications: email, messages, posts, anything leaving the workspace
- Exporting data outside the repo/workspace
- Creating, rotating, or sharing credentials; connecting new accounts or services
- Open-sourcing, relicensing, or publishing code, content, or data — an irreversible IP act

## Security defaults — apply unless the order overrides with written rationale

- No secrets in code, logs, tests, or fixtures; env vars documented in `.env.example`, never hardcoded
- Never weaken authentication, authorization, or tenant isolation for convenience — including in tests
- Validate inputs at boundaries (schema validation); encode outputs
- PII minimization: no new collection or logging of personal data without a stated requirement
- Database migrations ship with a rollback or mitigation plan
- New dependencies are justified in the order (fit, maintenance, supply-chain) and version-pinned
- Privileged or sensitive actions emit audit events
- Failures are structured and surfaced, never swallowed

## IP & copyright defaults — apply unless the order overrides with written rationale

- New dependencies must carry a license compatible with the project's posture. Default allowlist: MIT, Apache-2.0, BSD-2/3, ISC. Copyleft (GPL, LGPL, AGPL, SSPL) and source-available licenses are **ask-first** with rationale and scope analysis; unknown or unlicensed dependencies are disallowed. Record each new dependency's license in the order, and run a license scan as a verification guard on dependency-heavy orders.
- No verbatim copying of code from proprietary, client-owned, or unlicensed sources. Code adapted from documentation, examples, or generated output must be understood and integrated, and attribution preserved wherever the source license requires it (NOTICE files, license headers when vendoring). Never strip license files or copyright headers.
- Assets — images, fonts, icons, audio — require a known license and a recorded source. No scraped or unattributed assets in the product.
- **Cross-client isolation:** never reuse one client's proprietary code, data, prompts, or documents in another client's project. Client identifiers stay out of shared code, comments, and commit messages.
- No third-party trademarks, logos, or brand assets in the product without recorded clearance; public-facing names are ask-first before they ship.
- Publishing, open-sourcing, or relicensing anything is a hard stop (above).

## Contract bindings — the client contracts this project must honor

Contracts are implementation inputs, not background reading. The project's pack copy maintains a register — it starts **empty**, and only user-confirmed rows bind:

| Agreement | Binds (entity/project) | Location | Terms that bind engineering | Status |
|---|---|---|---|---|

Rules: registration is **entity-scoped** — before any row binds, identify which entity or venture owns this repository, and register only agreements that bind *that* entity for *this* project; an agreement belonging to a sibling venture or another client never binds here. The Step-1 sweep may **propose** candidates it finds in the repo, marked `Proposed — unconfirmed`; a proposed row constrains nothing until the user confirms it, and the confirmation or rejection is recorded in the Status column. Confirmed obligations relevant to the order's surface become constraints and acceptance criteria **with clause citations**, so every decision stays traceable to the requirement it satisfies. A conflict between the order and a bound contract is never resolved silently — it is an open question for the user, exactly like a book-mode contradiction. Contract deadlines feed sequencing (deadline-pull). And compliance is never claimed without evidence: the completion report maps clause → criterion → proof, and anything validated by other means is identified as such.

## Cost defaults

- Every full order declares an effort class at draft time (S / M / L) so cost is a reviewed expectation, not a surprise. If actual spend runs past roughly twice the declared class mid-execution, pause and report rather than grinding on — runaway effort is a signal the plan is wrong.
- Model-tier discipline: mechanical stages (renames, boilerplate, formatting, bulk edits) default to cheaper tiers where the environment supports delegation; top-tier effort is reserved for design, security-sensitive work, and verification. The envelope records the choice. Staffing follows the few-experts rule: one agent per order by default, a fresh session only for lane R/S independence or ∥ book tracks, depth from skills rather than extra agents.
- Anything creating **recurring or metered cost** — services, instances, paid tiers, API plans — falls under the spend hard stop, including "free" tiers that auto-upgrade. Scratch resources are torn down at close.
- Token discipline is a cost control: cite static text by version, sweep once, summarize deltas. The completion report records actual spend (tokens and wall-clock where measurable) so cost per order is auditable alongside everything else.

## Domain contracts — apply when an order touches the domain

A domain contract is a standing standard for one enumerable unit of the product (a screen, an endpoint, a table). When an order touches a contract's domain, enumerate the units the order touches, and the contract's items become acceptance criteria and verification obligations for each unit — automatically, without the user asking. In a full audit ("bring everything up to contract"), inventory the domain's units FIRST and show the inventory before auditing: a missed unit is a failed audit. Fix by contract item, not by unit, so fixes stay consistent, and guard with cheap automated checks so the contract holds for units added later.

### Screen contract (UI) — every screen a user can reach: routes, pages, modals, drawers

1. One clear primary action button per screen, with visible disabled and loading states.
2. A safe exit on every screen — Back, Cancel, or Close — that never discards user data without a confirmation.
3. Destructive actions are visually distinct, require a confirmation step, and offer undo where feasible.
4. Every interactive element is keyboard-reachable (tab order matches visual order), has a visible focus state, an accessible name (text or aria-label), and a hit target of at least 44×44px.
5. Every screen has real loading, empty, and error states, and each offers a next step (retry, help) — no dead ends.
6. Every action gives success/failure feedback, and error messages say what to do next.
7. A help/support affordance is reachable from every screen.
8. Consistency: the same action uses the same label, placement, and shared component everywhere — extend the component library, no per-screen one-offs.

Verification guards for this contract: render tests asserting required elements per screen; an axe-core accessibility pass (pre-approved devDependency); a keyboard-only walkthrough of the most-used flows.

### Brand contract — every screen, email, export and generated document

1. Code is brand-neutral. The brand comes only from persisted settings: brand name, logo (light and dark), wordmark, brandmark, favicon, color palette, light/dark/system mode. Settings are editable by an authorized role, overridable per environment, and previewed live before saving.
2. **Attribution (optional, set in this pack):** `Attribution line: none` by default. If the project owner sets one (for example "Powered by <studio>"), it renders from one shared component directly beneath the configured brand everywhere the brand appears, and no tenant setting hides, replaces or restyles it out of view.
3. **Ownership notice (optional, set in this pack):** `Ownership notice: none` by default. If set, it appears in the about, legal or settings section.
4. No brand names, logos or brand colors are hardcoded in components, copy, CSS, templates, metadata or generated documents. Theming flows through design tokens loaded from settings and applied at render/export boundaries. Changing the brand requires no code change or redeploy.
5. Color suggestions are offered from the logo or primary color, and every palette is checked for WCAG AA contrast in both modes; unreadable combinations are rejected with a suggested fix.
6. Uploaded assets are validated (type, size, dimensions) and SVGs sanitized; missing or invalid settings fall back to neutral defaults (plus the attribution line, if one is set).
7. If a confirmed contract binding forbids the attribution, the order stops and asks the owner.

Verification guards: a settings-change test proving screens and exports re-brand with no source edit; where an attribution line is set, a presence test for it beneath the brand on every screen and export; a static scan for hardcoded brand strings and colors outside default tokens; light and dark render tests with contrast checks; a malicious-SVG upload test.

### Style contract (source) — OPT-IN, project-local, never a standing default

A house style (a style spec the owner supplies, kept in the project, e.g. `docs/style.md`) applies **only** where the project has opted in: the repo carries a `STYLE.md` declaring the style, or the user explicitly enables it for this project. It is never imposed by default, because a standing style rule is unsafe across repositories: it must not override a repo's existing conventions (AGENTS.md, CONTRIBUTING, lint configs — **existing conventions win** unless the user says otherwise), must not brand client-owned or work-for-hire code absent binding permission, and language-specific idioms apply only to projects in that language — other repos take at most the stack-agnostic parts, again only when opted in. For a new user-owned greenfield repo, offer the style once at the confirmation step; the user's answer is the opt-in record. Where opted in: cite the spec by version, apply its per-unit rules, guard it with the repo's formatters and linters, and keep retrofits behavior-frozen.

## Process defaults

- Small verifiable increments; build and tests stay green between increments
- Evidence over claims — anything unvalidated is labeled as such
- Scope changes go to Deviations & discoveries, never silent expansion
- Default permission envelope: reading, editing, and testing inside the work locations is allowed; read-only research of public docs and the web is allowed (research before deciding; no client data, secrets or internal details in queries); installing dependencies, running local migrations, and delegating to other agent sessions are ask-first (grantable at the confirmation step); everything under hard stops is disallowed
