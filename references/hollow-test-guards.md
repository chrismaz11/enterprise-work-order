# Hollow-test guards

Enterprise work orders V8.6 reference. Extracted from AGENTS.md §6. Load when: writing any test, or before counting any test result as evidence. The core AGENTS.md (§1–§3) still binds; where this file and the core differ, the stricter rule wins.

- Tests run as the least-privileged role the app uses in production, never as a DB superuser or service role, so RLS and grants are really exercised. Each policy has a test that fails when the policy is removed.
- A test must call product code. Tests that compare a fixture with itself, assert on their own setup, or mock the unit under test are not evidence. Spot-check by breaking the code: the test must go red.
- Skipped or placeholder tests never count. CI reports skip counts; a skip on a mandatory criterion means `INCOMPLETE`.
- CI evidence is recorded from `main` after merge, not only from the PR.
- The live app exposes its version or commit in a health check, so live evidence names the exact build.

Spot-check before recording evidence: break the code under test (or remove the policy) and confirm the test goes red; restore it and confirm green.
