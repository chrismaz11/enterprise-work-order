# Intake and authorization

## Required intake record

Inspect before asking. Record the project owner, repository path, governing instructions and contracts, environment, ownership boundary, protected resources, dirty-repository state, request type, execution mode, work locations, and authorization envelope in canonical JSON. A missing ownership boundary or authorization scope blocks edits to the affected target.

| Topic | Ask only when undiscoverable or material | Required record |
|---|---|---|
| Project routing | Multiple plausible repositories or owners | Repository, owner, relevant instruction paths, selected work location |
| Scope | The request could include more than one user journey or system | In-scope and out-of-scope outcomes, affected users, protected resources |
| Authority | The request could cross a boundary | Allowed actions, ask-first actions, disallowed actions, named approver |
| Acceptance | “Done” or environment level is ambiguous | Testable criterion, required environment, verification method |
| Risk or cost | Architecture, tenancy, PII, paid resource, or irreversible impact varies | Decision, rationale, options, risk, stop condition |

## Interview behavior

Ask the owner one material question at a time, in order, and wait for each answer before asking the next. Keep the full ordered list persisted so nothing is left behind. Do not ask questions answered by repository context. Persist each answer with provenance; chat text alone never authorizes work.

For every question, use this compact structure:

| Field | Required content |
|---|---|
| Exact decision | The specific unresolved choice |
| Why it matters | Scope, security, cost, architecture, acceptance, or external-action consequence |
| Recommendation | Default option and rationale |
| Options | Two or three concrete choices with consequences |
| Blocked work | Exact slice or gate that cannot proceed |

## Authorization boundary

Implementation authorization allows safe, ordinary, in-scope local edits and tests. It does **not** authorize separately gated actions.

| Action | Default | Required control |
|---|---|---|
| Read repository and instructions | Allowed | Keep findings in canonical state |
| Edit explicitly permitted local paths | Allowed once implementation is authorized | Preserve unrelated changes |
| Run local tests | Allowed | Record result as evidence |
| Read-only web research of public docs | Allowed | No client data, secrets or internal details in queries; record sources |
| Install dependency, local migration, CI change | Ask first | Persist a decision or grant |
| Deploy, production migration/data, credentials, spend, external message, merge, deletion, installation, replacement | Disallowed pending live approval | Run `check-action`; record an explicit approval before action |
| Merge plus `main`'s automatic deploy, only where the project's `AGENTS.md` turns on auto-merge and every check in `auto-merge.md` passes | Allowed under that opt-in rule | Run the checks; record `record-approval` with approver "project auto-merge rule, AGENTS.md §1"; verify health; revert on failure |

## Dirty repositories and secrets

Run `audit-repository` before editing a Git repository. A dirty result is a boundary, not an invitation to clean it: do not reset, checkout, stash, rebase, force-push, delete, or overwrite unrelated changes. Record the observed status and only work in the authorized paths.

Never place credentials, tokens, passwords, private keys, or tenant data in canonical state, fixtures, reports, or logs. The deterministic engine rejects credential-like strings; redact input before recording it. On authorization uncertainty, tenant ambiguity, production data, destructive operations, or external side effects, fail closed and set a precise blocker.
