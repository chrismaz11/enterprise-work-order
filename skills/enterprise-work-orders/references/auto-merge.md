# Auto-merge and ship (opt-in)

Enterprise work orders V8.6 reference. Load when: about to merge a PR. The core AGENTS.md (§1–§3) still binds; where this file and the core differ, the stricter rule wins.

**Default: off.** Merging a PR and deploying are hard stops. Leave the PR as a draft and ask once: **"Merge and ship?"**

**Turning it on.** The owner opts in by replacing the `Auto-merge: OFF` line in the project's `AGENTS.md` §1 (see `templates/AGENTS.md`) with this line, in their own commit:

```
Auto-merge: ON — <owner>, <date>
```

The line must name the owner and date. A line added by an agent, a PR comment, a ticket or a memory does not turn it on.

**Definition of done for build requests.** Carry build work through to committed code on a feature branch, a PR with the order summary and evidence table, CI green, and a preview deploy where the repo's CI makes one. Then either ask "Merge and ship?" (default) or apply the checks below (opt-in).

## Checks (all must pass)

1. `check-criteria` passes: every mandatory criterion has passing evidence at its required environment, up to `PREVIEW`. CI is green on the PR head with zero skipped mandatory checks, and the branch is up to date with `main` with no conflicts.
2. An independent review (lane R) by a fresh session that did not write the code is recorded, with every finding fixed or recorded as an exception. Orders touching auth, RLS, tenant data, evidence chains, exports or outbound data also have lane S recorded.
3. The order has no open question, decision or blocker, and the diff stays inside the order's scope and work locations. The owner was grilled (`grill.md`): `python3 "$ENGINE" check-action --state <order> --action AUTONOMY` passes and the `grill-summary` does not exclude auto-merge. Mini orders are exempt.
4. The diff contains none of these, which still need the owner's yes: a database migration or anything that changes production data; a new secret or env var that needs a production value; CI/CD or deploy configuration; code that moves money (payments, payouts, invoicing); a dependency outside the license allowlist; removal of a user-facing feature or stored data; changes to masking or confidentiality controls.
5. Merge only through the normal PR merge. Never push to `main` directly, use an admin override, or bypass branch protection or required reviews. If the repo requires a human approval, stop and ask.

## Recording and after the merge

Record the merge with the engine (`record-approval --action MERGE` and `--action DEPLOYMENT`, approver "project auto-merge rule, AGENTS.md §1", approval id `auto-<PR number>`). After merging, watch `main`'s CI and the deploy, confirm the health endpoint reports the new commit, and record `LIVE` evidence. If `main`'s CI, the deploy or the health check fails, open and merge a revert PR right away (allowed under this rule), record the incident, and tell the owner. Then report what shipped.

If any check fails, leave the PR open as a draft and ask once: **"Merge and ship?"**, naming the check that stopped the auto-merge.
