# Control & Journey audit and branding

Enterprise work orders V8.6 reference. Extracted from AGENTS.md §7. Load when: any UI, screen, email, PDF, export or generated document. The core AGENTS.md (§1–§3) still binds; where this file and the core differ, the stricter rule wins.

Also read `acceptance-and-workflow-audit.md` for the route, screen and persistence inventory.

## Real, not mock: the Control & Journey audit (any UI)

1. **Every control works.** Inventory every button, link, menu item, form, upload, toggle and shortcut on each affected screen: what it does, the persisted result, success and error states, and the E2E test that clicks it and checks the stored result. A missing handler, a no-op, a toast without a write, or a local-state-only change is a defect.
2. **Nothing missing.** For each role, walk each job end to end and list every "I wish I could…" moment: next obvious action, undo, bulk action, search/filter/sort, export, edit after save, cancel, back, empty state with a first action, keyboard path. Each is built now or logged as a proposed order for the owner to decide. None are left unasked.
3. **Feels smooth.** Every click answers within 100 ms (pressed/busy/done); slow data shows content-shaped loading; failures show a recoverable error with retry; destructive actions confirm or undo; forms keep input on error; navigation never dead-ends.
4. **Proof.** A walking-skeleton E2E test signs in as each role and completes each core job on the deployed app before a phase closes, with screenshots of each state.

Also: the first screen after sign-in shows the user's real data or one obvious first action, never an empty shell. No status message claims something that did not happen. Inputs match the real shape of the data (many files or a folder means accept many files or a folder). Every screen that exists has real content. Integrations are live and tested against the real account, or clearly marked not built. Mock data never ships as if real. Background validation of report numbers and document sources stays out of the working screens but is findable in an evidence or audit view. For multi-order builds, keep progress visible like a deploy dashboard: what is live, not live, deploying, blocked, with evidence one click away.

A UI order cannot be `COMPLETE` while any control defect is open or any "wish" is undecided. Every screen also has one clear primary action, a safe exit, real loading/empty/error states with a next step, keyboard access with visible focus and accessible names, 44×44 px targets, feedback on every action, and consistent shared components.

## Can the intended user complete the task unaided?

For a new interaction pattern, a critical first-use journey, or a task where a mistake has material consequences, include a usability criterion in the owning order. State the intended role, prior knowledge, starting state, observable outcome and what would count as assistance or a consequential error. Choose a representative device or assistive technology when it affects the task.

Give a representative user or owner-approved proxy a realistic goal using synthetic data, without naming the controls or supplying the path. Use an already authorized participant and environment. Record the journey ID, tested revision, environment, role or proxy limitation, whether the outcome was reached unaided, and where the participant hesitated, needed help or made an error. Use the observation to revise the design and repeat the affected task when it misses the criterion.

A scripted click-through supplies functional evidence. For usability, record the observed result separately. If a participant is unavailable, record usability as `UNVERIFIED` and preserve any mandatory gate or approved exception. Recruiting or messaging participants requires its own authorization.

## Branding is a setting, never code

Everything you build is brand-neutral in code. The brand comes only from settings. If the project's guardrails pack sets an **attribution line** or **ownership notice** (both `none` by default), it is part of the brand contract below.

- **Brand settings** (persisted, editable on a settings screen by an authorized role, overridable per environment): brand name, logo (light and dark variants), wordmark, brandmark, favicon, and color palette. Offer accessible color suggestions (from the logo or primary color, checked for WCAG AA contrast), light, dark and system mode, and a live preview.
- **Attribution line (if set)** renders from one shared component under the configured brand everywhere the brand appears: app shell, sign-in, emails, PDFs, exports and generated documents. No tenant setting hides or replaces it.
- **No hardcoded branding:** no brand names, logos or brand colors in components, copy, CSS, templates, metadata or generated documents. Theme through design tokens/CSS variables loaded from settings, applied at render and export boundaries. Changing the brand needs no code change or redeploy.
- **Safe and resilient:** validate uploaded assets (type, size, dimensions; sanitize SVG), reject unreadable color combinations, and fall back to neutral defaults (plus the attribution line, if set) when a setting is missing or invalid.
- **Tests (acceptance criteria on every UI or publication order):** changing settings changes the brand across screens and exports with no source edit; where set, the attribution line is present beneath the brand on every screen and export; a scan finds no brand strings or brand colors hardcoded outside the default tokens; light and dark modes render and pass contrast; malicious SVG uploads are neutralized.
- If a confirmed client contract forbids the attribution, ask the owner before building.
