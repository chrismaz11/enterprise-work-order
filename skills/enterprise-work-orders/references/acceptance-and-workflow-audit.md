# Acceptance and workflow audit

## Whole-journey inventory

For a dashboard or application, inventory the whole affected user journey before declaring scope or readiness. Record each route, screen, modal, button, form, API operation, persistence path, permission rule, loading state, empty state, error state, retry or recovery path, and audit trail in canonical state or an attached inventory file. A skipped unit is an unverified unit.

| Unit | Required proof |
|---|---|
| Visible control | Accessible label, enabled/disabled/loading behavior, real handler, success and failure feedback |
| Form | Boundary validation, permissions, duplicate handling, error recovery, explicit success state |
| API operation | Input validation, authorization, structured failure, persistence or intentional non-persistence, audit event where privileged |
| Persistence path | Durable write, reload or fresh-session read, correct tenant scoping, error recovery |
| User journey | Positive path, negative path, persistence, permissions, recovery, and observable outcome |

A button, preview, placeholder, mock response, local-state update, or parse-only upload is **not** a completed persistent workflow.

## Required dashboard checks

### Add New Client

A client-creation flow is incomplete unless it validates required values, persists a durable record, reloads the record, enforces permissions and tenant boundaries, handles duplicates deterministically, provides errors and recovery, and displays the new client on every required screen. Test the positive flow, invalid data, duplicate attempt, unauthorized actor, tenant isolation, failure recovery, and fresh reload.

### Bulk client import

A file parser is not an import workflow. Verify intake, schema and row validation, explicit review or error report, persistence, idempotency or duplicate behavior, permission checks, tenant isolation, audit evidence, recovery after partial failure, and reload. Label a parse-only uploader as `PARSE_ONLY_IMPORT` and block readiness.

### Document drag-and-drop with human review

The workflow is incomplete unless it verifies file classification, record matching, an explicit human review gate, durable filing after approval, clear errors and recovery, audit evidence, and tenant isolation. A local drag state or optimistic preview is not filing. Test rejected classification, unmatched record, denied user, review rejection, persistence after approval, retry after failure, audit-event presence, and cross-tenant denial.

## Deterministic audit helper

The bundled helper always runs generic checks (routes and controls inventoried, no visible mock/placeholder/local-state control, no parse-only uploader). Product obligations are declared in the inventory under `required_workflows`: each entry names a workflow, the properties that must be proven `true` on its control, and optionally `screens_required`. Derive these from the product's approved journeys; nothing product-specific is built in. `fixtures/dashboard-functional.json` is a worked example.

```json
{"routes": ["/clients"],
 "required_workflows": [{"name": "Add New Client", "properties": ["validates", "persists", "reloads", "permission_checked", "duplicate_handled"], "screens_required": true}],
 "controls": [{"name": "Add New Client", "type": "form", "implementation": "persistent", "validates": true, "persists": true, "reloads": true, "permission_checked": true, "duplicate_handled": true, "appears_on_screens": ["/clients"]}]}
```

Run:

```bash
python3 scripts/work_order.py audit-workflow --inventory workflow-inventory.json --output audit.json
```

The command exits nonzero for critical missing or nonfunctional workflows. It detects missing or unproven required workflows, visible nonpersistent controls and parse-only uploads, and warns when no required workflows are declared. It is a floor, not a substitute for the user-journey evidence required by the work order.
