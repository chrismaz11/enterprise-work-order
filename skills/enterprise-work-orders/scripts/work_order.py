#!/usr/bin/env python3
"""Deterministic enterprise work-order state engine.

The engine intentionally uses only Python's standard library. It owns canonical
JSON validation, lifecycle transitions, decisions, approvals, evidence,
workflow audits, report rendering, package construction, and package checks.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "1.0.0"
EVIDENCE_LEVELS = {"LOCAL": 1, "CI": 2, "PREVIEW": 3, "STAGING": 4, "LIVE": 5}
EVIDENCE_OUTCOMES = {"PASS", "FAIL", "BLOCKED", "UNVERIFIED"}
LIFECYCLE = {
    "DRAFT": {"AWAITING_DECISIONS", "APPROVED", "BLOCKED"},
    "AWAITING_DECISIONS": {"APPROVED", "BLOCKED", "INCOMPLETE"},
    "APPROVED": {"IN_PROGRESS", "BLOCKED"},
    "IN_PROGRESS": {"VALIDATING", "BLOCKED", "INCOMPLETE"},
    "VALIDATING": {"COMPLETE", "APPROVED_EXCEPTION", "BLOCKED", "INCOMPLETE", "IN_PROGRESS"},
    "BLOCKED": {"AWAITING_DECISIONS", "APPROVED", "IN_PROGRESS", "INCOMPLETE"},
    "INCOMPLETE": {"IN_PROGRESS", "AWAITING_DECISIONS", "BLOCKED"},
    "APPROVED_EXCEPTION": set(),
    "COMPLETE": set(),
}
GATED_ACTIONS = {
    "DEPLOYMENT", "MIGRATION", "CREDENTIAL_CHANGE", "SPENDING", "EXTERNAL_COMMUNICATION",
    "DELETION", "PRODUCTION_DATA", "MERGE", "INSTALLATION", "REPLACEMENT",
    # Autonomous running (autopilot decisions, unattended building, auto-merge) is itself gated:
    # the owner is grilled first and approves, see references/grill.md.
    "AUTONOMY",
}
PLACEHOLDER_RE = re.compile(r"(?i)(\bTODO\b|\bTBD\b|\bFIXME\b|\bREPLACE_ME\b|<[^>\n]+>)")
ENGINE_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ENGINE_ROOT / "references" / "work-order.schema.json"
SECRET_PATTERNS = [
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"),
    re.compile(r"(?i)\b(password|secret|token|api[_-]?key)\s*[:=]\s*['\"]?[^\s'\"]{8,}"),
]


class WorkOrderError(Exception):
    """A user-correctable work-order failure."""


def now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def load_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise WorkOrderError(f"State file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise WorkOrderError(f"Invalid JSON in {path}: {exc.msg} at line {exc.lineno}") from exc
    if not isinstance(data, dict):
        raise WorkOrderError(f"State root must be an object: {path}")
    return data


def save_json(path: Path, state: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(path)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def scan_secrets(value: Any, path: str = "$") -> list[str]:
    findings: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            findings.extend(scan_secrets(item, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            findings.extend(scan_secrets(item, f"{path}[{index}]"))
    elif isinstance(value, str):
        for pattern in SECRET_PATTERNS:
            if pattern.search(value):
                findings.append(path)
                break
    return findings


def redact(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: redact(item) for key, item in value.items()}
    if isinstance(value, list):
        return [redact(item) for item in value]
    if isinstance(value, str) and scan_secrets(value):
        return "[REDACTED: credential-like content]"
    return value


def scalar_strings(value: Any) -> list[str]:
    if isinstance(value, dict):
        return [text for item in value.values() for text in scalar_strings(item)]
    if isinstance(value, list):
        return [text for item in value for text in scalar_strings(item)]
    return [value] if isinstance(value, str) else []


def placeholder_findings(state: dict[str, Any]) -> list[str]:
    findings: list[str] = []
    def visit(value: Any, path: str) -> None:
        if isinstance(value, dict):
            for key, item in value.items():
                visit(item, f"{path}.{key}")
        elif isinstance(value, list):
            for index, item in enumerate(value):
                visit(item, f"{path}[{index}]")
        elif isinstance(value, str) and PLACEHOLDER_RE.search(value):
            findings.append(path)
    visit(state, "$")
    return findings


def superseded_ids(state: dict[str, Any]) -> set[str]:
    """Decision ids replaced by a later decision's explicit `supersedes` link."""
    return {
        str(decision["supersedes"]) for decision in state.get("decisions", [])
        if isinstance(decision, dict) and decision.get("supersedes")
    }


def supersession_findings(state: dict[str, Any]) -> list[str]:
    """Each `supersedes` link must name an earlier decision on the same topic, once, with a reason."""
    findings: list[str] = []
    earlier: dict[str, dict[str, Any]] = {}
    targeted: set[str] = set()
    for decision in state.get("decisions", []):
        if not isinstance(decision, dict):
            continue
        target = decision.get("supersedes")
        if target:
            prior = earlier.get(str(target))
            topic = str(decision.get("topic", "")).strip().casefold()
            if prior is None:
                findings.append(f"{decision.get('id')} supersedes unknown or later decision {target}")
            elif str(prior.get("topic", "")).strip().casefold() != topic:
                findings.append(f"{decision.get('id')} supersedes {target} on a different topic")
            if str(target) in targeted:
                findings.append(f"{target} is superseded more than once")
            if not str(decision.get("reason", "")).strip():
                findings.append(f"{decision.get('id')} supersedes {target} without a reason")
            targeted.add(str(target))
        earlier[str(decision.get("id"))] = decision
    return findings


def contradiction_findings(state: dict[str, Any]) -> list[str]:
    seen: dict[str, str] = {}
    findings: list[str] = []
    replaced = superseded_ids(state)
    for decision in state.get("decisions", []):
        if not isinstance(decision, dict) or str(decision.get("id")) in replaced:
            continue
        topic = str(decision.get("topic", "")).strip().casefold()
        value = str(decision.get("decision", "")).strip().casefold()
        if not topic or not value:
            continue
        if topic in seen and seen[topic] != value:
            findings.append(topic)
        seen[topic] = value
    return sorted(set(findings))


def required_fields() -> set[str]:
    return {
        "$schema", "schema_version", "work_order_id", "version", "title", "objective",
        "owning_project", "governing_instructions", "request_type", "execution_mode",
        "lifecycle_status", "requester", "approvers", "authorization_scope",
        "protected_resources", "assumptions", "decisions", "unresolved_questions",
        "requirements", "acceptance_criteria", "implementation_slices", "dependencies",
        "risks", "evidence_records", "approval_gates", "blocked_reasons",
        "approved_exceptions", "change_log", "final_completion_decision",
    }


def require_list(state: dict[str, Any], name: str, errors: list[str]) -> None:
    if not isinstance(state.get(name), list):
        errors.append(f"{name} must be an array")


def validate_schema_document(schema_path: Path = SCHEMA_PATH) -> list[str]:
    errors: list[str] = []
    try:
        schema = load_json(schema_path)
    except WorkOrderError as exc:
        return [f"JSON Schema cannot be loaded: {exc}"]
    if schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
        errors.append("JSON Schema must declare draft 2020-12")
    if schema.get("type") != "object":
        errors.append("JSON Schema root must be an object")
    required = schema.get("required")
    if not isinstance(required, list):
        errors.append("JSON Schema required must be an array")
    else:
        missing = sorted(required_fields() - set(required))
        if missing:
            errors.append("JSON Schema misses canonical required fields: " + ", ".join(missing))
    properties = schema.get("properties")
    if not isinstance(properties, dict):
        errors.append("JSON Schema properties must be an object")
    else:
        missing_properties = sorted(required_fields() - set(properties))
        if missing_properties:
            errors.append("JSON Schema misses canonical property definitions: " + ", ".join(missing_properties))
    return errors


def validate_structure(state: dict[str, Any]) -> list[str]:
    errors: list[str] = validate_schema_document()
    missing = sorted(required_fields() - set(state))
    if missing:
        errors.append("Missing required fields: " + ", ".join(missing))
    if state.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must equal {SCHEMA_VERSION}")
    if not isinstance(state.get("version"), int) or state.get("version", 0) < 1:
        errors.append("version must be a positive integer")
    for field in ["work_order_id", "title", "objective", "request_type", "execution_mode", "requester"]:
        if not isinstance(state.get(field), str) or not state.get(field, "").strip():
            errors.append(f"{field} must be a non-empty string")
    if product_order(state):
        product = state.get("product_acceptance")
        if state.get("request_type") != "PRODUCT_ACCEPTANCE" or not isinstance(product, dict):
            errors.append("Product acceptance order requires its product_acceptance configuration")
        elif not isinstance(product.get("baselines"), list):
            errors.append("Product acceptance baselines must be an array")
        else:
            approvals = set()
            for baseline in product["baselines"]:
                if (not isinstance(baseline, dict) or not isinstance(baseline.get("criteria"), list)
                        or not all(isinstance(baseline.get(k), str) and baseline[k].strip()
                                   for k in ("approval_id", "approver", "recorded_at"))):
                    errors.append("Invalid product baseline approval")
                    continue
                if baseline["approval_id"] in approvals:
                    errors.append("Product baseline approval IDs must be unique")
                approvals.add(baseline["approval_id"])
            if "revision" not in product or (product["revision"] is not None and not valid_revision(product["revision"])):
                errors.append("Invalid integrated candidate revision")
    if state.get("execution_mode") not in {"PLANNING", "REVIEW", "IMPLEMENTATION", "VALIDATION", "MONITORING", "RELEASE"}:
        errors.append("execution_mode must be PLANNING, REVIEW, IMPLEMENTATION, VALIDATION, MONITORING, or RELEASE")
    if state.get("lifecycle_status") not in LIFECYCLE:
        errors.append("lifecycle_status is invalid")
    if not isinstance(state.get("owning_project"), dict):
        errors.append("owning_project must be an object")
    else:
        for field in ["name", "repository", "ownership_boundary"]:
            if not isinstance(state["owning_project"].get(field), str) or not state["owning_project"].get(field):
                errors.append(f"owning_project.{field} must be a non-empty string")
    if not isinstance(state.get("authorization_scope"), dict):
        errors.append("authorization_scope must be an object")
    else:
        for field in ["allowed", "ask_first", "disallowed"]:
            require_list(state["authorization_scope"], field, errors)
    for field in [
        "governing_instructions", "approvers", "protected_resources", "assumptions", "decisions",
        "unresolved_questions", "requirements", "acceptance_criteria", "implementation_slices",
        "dependencies", "risks", "evidence_records", "approval_gates", "blocked_reasons",
        "approved_exceptions", "change_log",
    ]:
        require_list(state, field, errors)
    criteria = state.get("acceptance_criteria", [])
    if isinstance(criteria, list):
        seen_criteria: set[str] = set()
        for index, criterion in enumerate(criteria):
            prefix = f"acceptance_criteria[{index}]"
            if not isinstance(criterion, dict):
                errors.append(f"{prefix} must be an object")
                continue
            criterion_id = criterion.get("id")
            if not isinstance(criterion_id, str) or not criterion_id:
                errors.append(f"{prefix}.id must be non-empty")
            elif criterion_id in seen_criteria:
                errors.append(f"Duplicate acceptance criterion id: {criterion_id}")
            else:
                seen_criteria.add(criterion_id)
            if not isinstance(criterion.get("criterion"), str) or not criterion.get("criterion"):
                errors.append(f"{prefix}.criterion must be non-empty")
            if not isinstance(criterion.get("mandatory"), bool):
                errors.append(f"{prefix}.mandatory must be boolean")
            if criterion.get("required_environment") not in EVIDENCE_LEVELS:
                errors.append(f"{prefix}.required_environment must be an evidence label")
    for index, evidence in enumerate(state.get("evidence_records", [])):
        prefix = f"evidence_records[{index}]"
        if not isinstance(evidence, dict):
            errors.append(f"{prefix} must be an object")
            continue
        if evidence.get("environment") not in EVIDENCE_LEVELS:
            errors.append(f"{prefix}.environment must be an evidence label")
        if evidence.get("outcome") not in EVIDENCE_OUTCOMES:
            errors.append(f"{prefix}.outcome must be PASS, FAIL, BLOCKED, or UNVERIFIED")
        if not isinstance(evidence.get("criterion_id"), str) or not evidence.get("criterion_id"):
            errors.append(f"{prefix}.criterion_id must be non-empty")
        if scan_secrets(evidence):
            errors.append(f"{prefix} contains credential-like content")
    if scan_secrets(state):
        errors.append("Canonical state contains credential-like content")
    placeholders = placeholder_findings(state)
    if placeholders:
        errors.append("Unresolved placeholders at: " + ", ".join(placeholders[:10]))
    contradictions = contradiction_findings(state)
    if contradictions:
        errors.append("Contradictory decisions for topics: " + ", ".join(contradictions))
    errors.extend("Invalid decision supersession: " + finding for finding in supersession_findings(state))
    return sorted(set(errors))


def criterion_evidence(state: dict[str, Any], criterion_id: str) -> list[dict[str, Any]]:
    return [item for item in state.get("evidence_records", []) if item.get("criterion_id") == criterion_id]


def product_order(state: dict[str, Any]) -> bool:
    return state.get("request_type") == "PRODUCT_ACCEPTANCE" or "product_acceptance" in state


def valid_revision(value: Any) -> bool:
    return isinstance(value, str) and bool(re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", value))


def approved_baseline(state: dict[str, Any]) -> dict[str, Any]:
    product = state.get("product_acceptance")
    if not isinstance(product, dict):
        return {}
    history = product.get("baselines")
    if not isinstance(history, list) or not history or not isinstance(history[-1], dict):
        return {}
    return history[-1]


def product_blockers(state: dict[str, Any], require_candidate: bool = True) -> list[str]:
    if not product_order(state):
        return []
    if state.get("request_type") != "PRODUCT_ACCEPTANCE":
        return ["Product acceptance order lost its request type"]
    baseline = approved_baseline(state)
    criteria = state.get("acceptance_criteria", [])
    if not isinstance(criteria, list) or not any(isinstance(c, dict) and c.get("mandatory") is True for c in criteria):
        return ["No mandatory product journeys"]
    if (not baseline.get("approval_id") or not baseline.get("approver")
            or baseline.get("criteria") != criteria):
        return ["Current journeys do not match an explicitly approved baseline"]
    if require_candidate and not valid_revision(state["product_acceptance"].get("revision")):
        return ["No integrated candidate selected"]
    return []


def sufficient_pass(state: dict[str, Any], criterion: dict[str, Any]) -> bool:
    if product_order(state):
        if product_blockers(state):
            return False
        revision = state["product_acceptance"]["revision"]
        approval = approved_baseline(state)["approval_id"]
        for item in reversed(criterion_evidence(state, criterion["id"])):
            if (item.get("revision") == revision and item.get("baseline_id") == approval
                    and item.get("environment") == criterion["required_environment"]):
                return item.get("outcome") == "PASS"
        return False
    required = EVIDENCE_LEVELS[criterion["required_environment"]]
    return any(
        evidence.get("outcome") == "PASS" and EVIDENCE_LEVELS.get(evidence.get("environment"), 0) >= required
        for evidence in criterion_evidence(state, criterion["id"])
    )


def exception_for(state: dict[str, Any], criterion_id: str) -> dict[str, Any] | None:
    for exception in state.get("approved_exceptions", []):
        if product_order(state) and (
            product_blockers(state) or exception.get("revision") != state["product_acceptance"]["revision"]
            or exception.get("baseline_id") != approved_baseline(state)["approval_id"]
        ):
            continue
        if exception.get("criterion_id") == criterion_id and exception.get("approval_id"):
            return exception
    return None


def criteria_report(state: dict[str, Any]) -> list[dict[str, Any]]:
    report: list[dict[str, Any]] = []
    for criterion in state.get("acceptance_criteria", []):
        passed = sufficient_pass(state, criterion)
        exception = exception_for(state, criterion["id"])
        status = "PASS" if passed else "APPROVED_EXCEPTION" if exception else "UNMET"
        report.append({
            "id": criterion["id"], "mandatory": criterion["mandatory"],
            "required_environment": criterion["required_environment"], "status": status,
            "evidence_count": len(criterion_evidence(state, criterion["id"])),
        })
    return report


def mandatory_unmet(state: dict[str, Any], permit_exceptions: bool = False) -> list[str]:
    unmet: list[str] = product_blockers(state)
    for item in criteria_report(state):
        if item["mandatory"] and item["status"] != "PASS":
            if permit_exceptions and item["status"] == "APPROVED_EXCEPTION":
                continue
            unmet.append(item["id"])
    return unmet


def validate_state(state: dict[str, Any], strict_completion: bool = False) -> list[str]:
    errors = validate_structure(state)
    if state.get("lifecycle_status") == "COMPLETE":
        missing = mandatory_unmet(state, permit_exceptions=False)
        if missing:
            errors.append("COMPLETE is forbidden while mandatory criteria lack sufficient PASS evidence: " + ", ".join(missing))
        if state.get("final_completion_decision") != "COMPLETE":
            errors.append("COMPLETE requires final_completion_decision COMPLETE")
    if state.get("lifecycle_status") == "APPROVED_EXCEPTION":
        missing = mandatory_unmet(state, permit_exceptions=True)
        if missing:
            errors.append("APPROVED_EXCEPTION requires owner-approved exceptions for every unmet mandatory criterion: " + ", ".join(missing))
        for exception in state.get("approved_exceptions", []):
            if exception.get("owner_approval") is not True or not exception.get("approval_id"):
                errors.append("Every approved exception needs explicit owner_approval and approval_id")
    if strict_completion and state.get("lifecycle_status") not in {"COMPLETE", "APPROVED_EXCEPTION"}:
        errors.append("Final completion decision is not reached")
    return sorted(set(errors))


def append_change(state: dict[str, Any], change: str, actor: str = "work-order-engine") -> None:
    state["version"] = int(state.get("version", 0)) + 1
    state.setdefault("change_log", []).append({
        "version": state["version"], "timestamp": now(), "actor": actor, "change": change,
    })


def default_state(order_id: str, title: str, objective: str, mode: str, repository: str) -> dict[str, Any]:
    return {
        "$schema": "../references/work-order.schema.json",
        "schema_version": SCHEMA_VERSION,
        "work_order_id": order_id,
        "version": 1,
        "title": title,
        "objective": objective,
        "owning_project": {"name": Path(repository).name or "unknown", "repository": repository, "ownership_boundary": "Define before execution."},
        "governing_instructions": [],
        "request_type": "GENERAL",
        "execution_mode": mode,
        "lifecycle_status": "DRAFT",
        "requester": "unknown",
        "approvers": [],
        "authorization_scope": {"allowed": [], "ask_first": [], "disallowed": sorted(GATED_ACTIONS)},
        "protected_resources": [],
        "assumptions": [],
        "decisions": [],
        "unresolved_questions": [],
        "requirements": [],
        "acceptance_criteria": [],
        "implementation_slices": [],
        "dependencies": [],
        "risks": [],
        "evidence_records": [],
        "approval_gates": [],
        "blocked_reasons": [],
        "approved_exceptions": [],
        "change_log": [{"version": 1, "timestamp": now(), "actor": "work-order-engine", "change": "Initialized canonical work order."}],
        "final_completion_decision": None,
    }


def check_transition(state: dict[str, Any], target: str) -> None:
    current = state.get("lifecycle_status")
    if target not in LIFECYCLE:
        raise WorkOrderError(f"Unknown lifecycle state: {target}")
    if target not in LIFECYCLE.get(current, set()):
        raise WorkOrderError(f"Invalid lifecycle transition: {current} -> {target}")
    if target in {"APPROVED", "IN_PROGRESS"} and product_order(state):
        blockers = product_blockers(state, require_candidate=False)
        if blockers:
            raise WorkOrderError("; ".join(blockers))
    if target == "IN_PROGRESS" and state.get("execution_mode") in {"PLANNING", "REVIEW"}:
        raise WorkOrderError(f"{state['execution_mode']} work orders cannot execute implementation")
    if target == "COMPLETE":
        missing = mandatory_unmet(state, permit_exceptions=False)
        if missing:
            raise WorkOrderError("Cannot mark COMPLETE; mandatory criteria lack sufficient PASS evidence: " + ", ".join(missing))
    if target == "APPROVED_EXCEPTION":
        missing = mandatory_unmet(state, permit_exceptions=True)
        if missing:
            raise WorkOrderError("Cannot mark APPROVED_EXCEPTION; these criteria lack pass evidence or explicit owner exception: " + ", ".join(missing))


def require_action_approval(state: dict[str, Any], action: str) -> None:
    normalized = action.upper()
    if normalized not in GATED_ACTIONS:
        return
    for approval in state.get("approval_gates", []):
        if scan_secrets(approval):
            continue
        if approval.get("action", "").upper() == normalized and approval.get("status") == "APPROVED":
            return
    raise WorkOrderError(f"Approval required before gated action: {normalized}")


def audit_workflow(inventory: dict[str, Any]) -> list[dict[str, str]]:
    """Audit an inventory of user-visible workflows.

    Generic checks always run: routes and controls are inventoried, no visible
    control is a mock/placeholder/local-state fake, and no uploader is parse-only.
    Product-specific obligations are declared in the inventory itself under
    ``required_workflows``: each entry names a workflow, the properties that must
    be proven (``true``) on the matching control, and whether it must appear on
    named screens. Nothing product-specific is hard-coded here.
    """
    findings: list[dict[str, str]] = []
    if not isinstance(inventory, dict):
        return [{"severity": "CRITICAL", "code": "INVALID_INVENTORY", "message": "Workflow inventory must be an object."}]
    routes = inventory.get("routes", [])
    if not isinstance(routes, list) or not routes:
        findings.append({"severity": "CRITICAL", "code": "NO_ROUTE_INVENTORY", "message": "No affected routes are inventoried."})
    controls = inventory.get("controls", [])
    if not isinstance(controls, list):
        controls = []
        findings.append({"severity": "CRITICAL", "code": "NO_CONTROL_INVENTORY", "message": "No controls are inventoried."})
    names = {str(control.get("name", "")).casefold(): control for control in controls if isinstance(control, dict)}
    for control in controls:
        if not isinstance(control, dict):
            continue
        name = str(control.get("name", "unnamed control"))
        implementation = str(control.get("implementation", "")).casefold()
        if implementation in {"mock", "placeholder", "preview", "local-state", "fake", "none"}:
            findings.append({"severity": "CRITICAL", "code": "NONFUNCTIONAL_CONTROL", "message": f"{name} is visible but not a persistent workflow ({implementation})."})
        if str(control.get("type", "")).casefold() in {"file-uploader", "file uploader", "upload"} and control.get("parses_file") is True and control.get("persists") is not True:
            findings.append({"severity": "CRITICAL", "code": "PARSE_ONLY_IMPORT", "message": f"{name} parses input but does not complete a persistent import workflow."})
    required = inventory.get("required_workflows")
    if required is None:
        findings.append({"severity": "WARNING", "code": "NO_REQUIRED_WORKFLOWS", "message": "No required_workflows declared; only generic checks ran. Declare the product's approved journeys to audit them."})
        required = []
    elif not isinstance(required, list):
        findings.append({"severity": "CRITICAL", "code": "INVALID_REQUIRED_WORKFLOWS", "message": "required_workflows must be a list."})
        required = []
    for spec in required:
        if not isinstance(spec, dict) or not str(spec.get("name", "")).strip():
            findings.append({"severity": "CRITICAL", "code": "INVALID_REQUIRED_WORKFLOW", "message": "Each required workflow needs a name."})
            continue
        wf_name = str(spec["name"])
        control = names.get(wf_name.casefold())
        if not control:
            findings.append({"severity": "CRITICAL", "code": "MISSING_REQUIRED_WORKFLOW", "message": f"The required workflow '{wf_name}' is absent."})
            continue
        properties = spec.get("properties", [])
        if not isinstance(properties, list):
            findings.append({"severity": "CRITICAL", "code": "INVALID_REQUIRED_WORKFLOW", "message": f"'{wf_name}' properties must be a list."})
            properties = []
        for field in properties:
            if control.get(str(field)) is not True:
                findings.append({"severity": "CRITICAL", "code": "WORKFLOW_PROPERTY_UNPROVEN", "message": f"{wf_name} does not prove {str(field).replace('_', ' ')}."})
        if spec.get("screens_required") is True and (not isinstance(control.get("appears_on_screens"), list) or not control["appears_on_screens"]):
            findings.append({"severity": "CRITICAL", "code": "WORKFLOW_NOT_ON_SCREENS", "message": f"{wf_name} does not appear on required screens."})
    return findings


GAP_SEVERITIES = {"CRITICAL", "HIGH", "MEDIUM", "LOW"}
GAP_STATUSES = {"OPEN", "IN_ORDER", "FIXED", "ACCEPTED", "NOT_A_GAP"}
GAP_AREAS = {"tenancy", "auth", "data", "ui", "ai", "infra", "ops", "security", "tests", "docs", "other"}
# An unattended run may use only these actions. Everything else is refused (allowlist, not denylist).
SAFE_RUN_ACTIONS = {
    "read_repo", "edit_files", "run_tests", "run_builds", "create_branch", "commit",
    "push_feature_branch", "open_draft_pr", "update_draft_pr", "write_work_order_files",
    "read_only_web_research",
}
GATED_ACTION_WORDS = {
    "deploy", "deployment", "merge", "migrate", "migration", "spend", "spending", "delete", "deletion",
    "install", "installation", "replace", "replacement", "send_email", "external_communication",
    "credential_change", "production_data", "push_to_main", "autonomy",
}
MAX_RUN_MINUTES = 1440


def _finding(severity: str, code: str, message: str) -> dict[str, str]:
    return {"severity": severity, "code": code, "message": message}


def check_gap_register(register: Any) -> list[dict[str, str]]:
    """Validate a gap register produced by auditing existing software.

    A register is honest only if it declares what it examined and what it did not,
    gives every gap evidence with an environment, and closes a gap only with fix
    evidence at the required environment. Nothing product-specific is hard-coded.
    """
    if not isinstance(register, dict):
        return [_finding("CRITICAL", "INVALID_REGISTER", "The gap register must be an object.")]
    findings: list[dict[str, str]] = []
    for leak in scan_secrets(register):
        findings.append(_finding("CRITICAL", "SECRET_IN_REGISTER", f"Credential-like content at {leak}."))
    for key in ("subject", "source_revision", "audited_at"):
        if not str(register.get(key, "")).strip():
            findings.append(_finding("CRITICAL", "MISSING_FIELD", f"The register needs '{key}'."))
    coverage = register.get("coverage")
    if not isinstance(coverage, dict) or not isinstance(coverage.get("areas_checked"), list) or not coverage["areas_checked"]:
        findings.append(_finding("CRITICAL", "NO_COVERAGE_DECLARATION", "Declare coverage.areas_checked: a register must say what it examined."))
    elif "areas_not_checked" not in coverage:
        findings.append(_finding("WARNING", "NOT_CHECKED_UNDECLARED", "Declare coverage.areas_not_checked (an empty list only if nothing was skipped)."))
    elif coverage["areas_not_checked"]:
        findings.append(_finding("WARNING", "AREAS_NOT_CHECKED", "Not examined: " + ", ".join(str(a) for a in coverage["areas_not_checked"]) + ". The register says nothing about them."))
    gaps = register.get("gaps")
    if not isinstance(gaps, list):
        findings.append(_finding("CRITICAL", "INVALID_GAPS", "'gaps' must be a list."))
        gaps = []
    elif not gaps:
        findings.append(_finding("WARNING", "NO_GAPS_FOUND", "An audit that finds nothing is more likely incomplete than perfect; confirm its coverage."))
    seen: set[str] = set()
    for gap in gaps:
        if not isinstance(gap, dict):
            findings.append(_finding("CRITICAL", "INVALID_GAP", "Each gap must be an object."))
            continue
        gid = str(gap.get("id", "")).strip()
        if not gid:
            findings.append(_finding("CRITICAL", "MISSING_GAP_ID", "A gap has no id."))
            gid = "(no id)"
        elif gid in seen:
            findings.append(_finding("CRITICAL", "DUPLICATE_GAP_ID", f"{gid} appears more than once."))
        seen.add(gid)
        if not str(gap.get("title", "")).strip():
            findings.append(_finding("CRITICAL", "MISSING_FIELD", f"{gid} needs a title."))
        if gap.get("area") not in GAP_AREAS:
            findings.append(_finding("CRITICAL", "BAD_AREA", f"{gid} area must be one of {sorted(GAP_AREAS)}."))
        severity, status = gap.get("severity"), gap.get("status")
        if severity not in GAP_SEVERITIES:
            findings.append(_finding("CRITICAL", "BAD_SEVERITY", f"{gid} severity must be one of {sorted(GAP_SEVERITIES)}."))
        if status not in GAP_STATUSES:
            findings.append(_finding("CRITICAL", "BAD_STATUS", f"{gid} status must be one of {sorted(GAP_STATUSES)}."))
        evidence = gap.get("evidence")
        best_seen, best_fix = 0, 0
        if not isinstance(evidence, list) or not evidence:
            findings.append(_finding("CRITICAL", "NO_EVIDENCE", f"{gid} has no evidence: a gap nobody observed is a guess."))
        else:
            for item in evidence:
                if not isinstance(item, dict) or not str(item.get("ref", "")).strip() or not str(item.get("observed", "")).strip():
                    findings.append(_finding("CRITICAL", "INVALID_EVIDENCE", f"{gid} evidence needs a re-runnable 'ref' and what was 'observed'."))
                    continue
                environment = item.get("environment")
                if environment == "UNVERIFIED":
                    continue
                if environment not in EVIDENCE_LEVELS:
                    findings.append(_finding("CRITICAL", "INVALID_EVIDENCE", f"{gid} evidence environment must be one of {sorted(EVIDENCE_LEVELS)} or UNVERIFIED."))
                    continue
                level = EVIDENCE_LEVELS[environment]
                best_seen = max(best_seen, level)
                if item.get("kind") == "fix":
                    best_fix = max(best_fix, level)
            if best_seen == 0 and status in {"OPEN", "IN_ORDER"} and severity in {"CRITICAL", "HIGH"}:
                findings.append(_finding("WARNING", "UNOBSERVED_SEVERE_GAP", f"{gid} is ranked {severity} on unverified evidence only; observe it first."))
        order = str(gap.get("order", "")).strip()
        if status == "IN_ORDER" and not order:
            findings.append(_finding("CRITICAL", "IN_ORDER_WITHOUT_ORDER", f"{gid} is IN_ORDER but names no order."))
        if status == "FIXED":
            required = gap.get("required_environment", "CI")
            if required not in EVIDENCE_LEVELS:
                findings.append(_finding("CRITICAL", "BAD_REQUIRED_ENVIRONMENT", f"{gid} required_environment must be one of {sorted(EVIDENCE_LEVELS)}."))
            elif best_fix < EVIDENCE_LEVELS[required]:
                findings.append(_finding("CRITICAL", "FIXED_WITHOUT_PROOF", f"{gid} is FIXED but has no 'fix' evidence at {required} or higher."))
            if not order:
                findings.append(_finding("CRITICAL", "FIXED_WITHOUT_ORDER", f"{gid} is FIXED but names no order that fixed it."))
        if status == "ACCEPTED" and not str(gap.get("exception", "")).strip():
            findings.append(_finding("CRITICAL", "ACCEPTED_WITHOUT_EXCEPTION", f"{gid} is ACCEPTED without an owner-approved exception."))
        if status == "NOT_A_GAP" and not str(gap.get("reason", "")).strip():
            findings.append(_finding("CRITICAL", "NOT_A_GAP_WITHOUT_REASON", f"{gid} is NOT_A_GAP without a reason."))
    return findings


def validate_run_charter(charter: Any, state: dict[str, Any] | None = None) -> list[dict[str, str]]:
    """Validate the charter that bounds an unattended run. Fails closed.

    Only allowlisted actions may appear; gated actions never can. The run needs a
    window, a budget, stop conditions, checkpoints, a report and a kill switch.
    With ``state``, the owner's recorded AUTONOMY approval must match the charter.
    """
    if not isinstance(charter, dict):
        return [_finding("CRITICAL", "INVALID_CHARTER", "The run charter must be an object.")]
    findings: list[dict[str, str]] = []
    for leak in scan_secrets(charter):
        findings.append(_finding("CRITICAL", "SECRET_IN_CHARTER", f"Credential-like content at {leak}."))
    for key in ("order", "run_id", "autonomy_approval_id", "kill_switch", "data_boundary"):
        if not str(charter.get(key, "")).strip():
            findings.append(_finding("CRITICAL", "MISSING_FIELD", f"The charter needs '{key}'."))
    report = charter.get("report")
    if not (isinstance(report, str) and report.strip()) and not (isinstance(report, dict) and report):
        findings.append(_finding("CRITICAL", "NO_REPORT", "Say where and when the run reports."))
    window = charter.get("window")
    minutes = window.get("max_wall_clock_minutes") if isinstance(window, dict) else None
    if isinstance(minutes, bool) or not isinstance(minutes, int) or not 1 <= minutes <= MAX_RUN_MINUTES:
        findings.append(_finding("CRITICAL", "BAD_WINDOW", f"window.max_wall_clock_minutes must be a whole number from 1 to {MAX_RUN_MINUTES}."))
    budget = charter.get("budget") if isinstance(charter.get("budget"), dict) else {}
    spend = budget.get("max_spend_usd")
    if isinstance(spend, bool) or not isinstance(spend, (int, float)) or spend < 0:
        findings.append(_finding("CRITICAL", "BAD_BUDGET", "budget.max_spend_usd must be a number, 0 or more (0 means no spend)."))
    for key, minimum in (("max_prs", 0), ("max_commits", 1)):
        value = budget.get(key)
        if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
            findings.append(_finding("CRITICAL", "BAD_BUDGET", f"budget.{key} must be a whole number of at least {minimum}."))
    actions = charter.get("allowed_actions")
    if not isinstance(actions, list) or not actions:
        findings.append(_finding("CRITICAL", "NO_ALLOWED_ACTIONS", "List the exact actions this run may take."))
        actions = []
    for action in actions:
        name = str(action).strip().lower()
        if name.upper() in GATED_ACTIONS or name in GATED_ACTION_WORDS:
            findings.append(_finding("CRITICAL", "GATED_ACTION_IN_CHARTER", f"'{action}' is a gated action; only the owner can approve it, live, never a charter."))
        elif name not in SAFE_RUN_ACTIONS:
            findings.append(_finding("CRITICAL", "ACTION_NOT_ALLOWLISTED", f"'{action}' is not an allowlisted run action ({', '.join(sorted(SAFE_RUN_ACTIONS))})."))
    stops = charter.get("stop_conditions")
    if not isinstance(stops, list) or len([s for s in stops if str(s).strip()]) < 3:
        findings.append(_finding("CRITICAL", "TOO_FEW_STOP_CONDITIONS", "Give at least three stop conditions."))
    checkpoints = charter.get("checkpoints")
    interval = checkpoints.get("interval_minutes") if isinstance(checkpoints, dict) else None
    if not isinstance(checkpoints, dict) or not str(checkpoints.get("state_file", "")).strip() or isinstance(interval, bool) or not isinstance(interval, int) or interval < 1:
        findings.append(_finding("CRITICAL", "NO_CHECKPOINTS", "checkpoints needs a state_file and a whole-number interval_minutes."))
    if state is not None:
        wanted = str(charter.get("autonomy_approval_id", "")).strip()
        approvals = [a for a in state.get("approval_gates", []) if isinstance(a, dict) and str(a.get("action", "")).upper() == "AUTONOMY" and a.get("status") == "APPROVED"]
        if not approvals:
            findings.append(_finding("CRITICAL", "AUTONOMY_NOT_APPROVED", "No recorded AUTONOMY approval: grill the owner first (references/grill.md)."))
        elif wanted and wanted not in {str(a.get("id", "")) for a in approvals}:
            findings.append(_finding("CRITICAL", "AUTONOMY_APPROVAL_MISMATCH", f"The recorded AUTONOMY approval is not '{wanted}'."))
    return findings


def render_markdown(state: dict[str, Any]) -> str:
    report = criteria_report(state)
    lines = [
        f"# {state['work_order_id']}: {state['title']}", "",
        "| Field | Value |", "|---|---|",
        f"| Status | {state['lifecycle_status']} |",
        f"| Mode | {state['execution_mode']} |",
        f"| Version | {state['version']} |",
        f"| Repository | `{state['owning_project']['repository']}` |", "",
        "## Objective", state["objective"], "",
        "## Authorization boundary", "",
        "| Allowed | Ask first | Disallowed |", "|---|---|---|",
        f"| {'; '.join(state['authorization_scope']['allowed']) or 'None'} | {'; '.join(state['authorization_scope']['ask_first']) or 'None'} | {'; '.join(state['authorization_scope']['disallowed']) or 'None'} |", "",
        "## Open questions", "",
    ]
    if state["unresolved_questions"]:
        lines += ["| ID | Question | Why it matters | Blocked work |", "|---|---|---|---|"]
        for question in state["unresolved_questions"]:
            lines.append(f"| {question.get('id', '')} | {question.get('question', '')} | {question.get('why', '')} | {question.get('blocked_work', '')} |")
    else:
        lines.append("No unresolved material questions are recorded.")
    lines += ["", "## Acceptance and evidence", "", "| Criterion | Mandatory | Required environment | Result | Evidence records |", "|---|---:|---|---|---:|"]
    for item in report:
        lines.append(f"| {item['id']} | {item['mandatory']} | {item['required_environment']} | {item['status']} | {item['evidence_count']} |")
    lines += ["", "## Blockers", ""]
    if state["blocked_reasons"]:
        for blocker in state["blocked_reasons"]:
            lines.append(f"- **{blocker.get('id', 'BLOCKED')}:** {blocker.get('reason', '')} {blocker.get('scope', '')}")
    else:
        lines.append("None recorded.")
    lines += ["", "## Completion decision", "", str(state.get("final_completion_decision") or "Not reached."), ""]
    return "\n".join(lines)


def status_report(state: dict[str, Any]) -> dict[str, Any]:
    criteria = criteria_report(state)
    by_status: dict[str, list[str]] = {"PASS": [], "APPROVED_EXCEPTION": [], "UNMET": []}
    for item in criteria:
        by_status[item["status"]].append(item["id"])
    return {
        "work_order_id": state["work_order_id"],
        "lifecycle_status": state["lifecycle_status"],
        "mode": state["execution_mode"],
        "passed": by_status["PASS"],
        "approved_exceptions": by_status["APPROVED_EXCEPTION"],
        "unmet": by_status["UNMET"],
        "blocked": [item.get("reason", "") for item in state.get("blocked_reasons", [])] + product_blockers(state),
        "unverified": [item["id"] for item in criteria if item["status"] == "UNMET" and not criterion_evidence(state, item["id"])],
    }


def collect_skill_files(root: Path) -> list[Path]:
    ignored_names = {"__pycache__", ".pytest_cache", ".DS_Store", "MANIFEST.sha256.json"}
    ignored_parts = {"artifacts", "dist", "__pycache__", ".pytest_cache"}
    return sorted(
        path for path in root.rglob("*")
        if path.is_file() and not any(part in ignored_parts for part in path.relative_to(root).parts)
        and path.name not in ignored_names and path.suffix != ".skill"
    )


def manifest_for(root: Path) -> list[dict[str, str]]:
    return [{"path": str(path.relative_to(root)).replace(os.sep, "/"), "sha256": sha256(path)} for path in collect_skill_files(root)]


def package_skill(root: Path, output: Path) -> list[dict[str, str]]:
    if not (root / "SKILL.md").is_file():
        raise WorkOrderError(f"SKILL.md not found in candidate root: {root}")
    manifest = manifest_for(root)
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for item in manifest:
            archive.write(root / item["path"], item["path"])
        archive.writestr("MANIFEST.sha256.json", json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest


def validate_package(package: Path, extract_to: Path) -> list[str]:
    errors: list[str] = []
    if not package.is_file():
        return [f"Package not found: {package}"]
    if extract_to.exists():
        return [f"Extraction destination already exists: {extract_to}"]
    try:
        with zipfile.ZipFile(package) as archive:
            names = archive.namelist()
            unsafe = [name for name in names if name.startswith("/") or ".." in Path(name).parts]
            if unsafe:
                return ["Package contains unsafe archive paths: " + ", ".join(unsafe)]
            archive.extractall(extract_to)
    except zipfile.BadZipFile:
        return [f"Invalid ZIP-based .skill package: {package}"]
    manifest_path = extract_to / "MANIFEST.sha256.json"
    if not manifest_path.is_file():
        errors.append("Package is missing MANIFEST.sha256.json")
    else:
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            errors.append("Package manifest is invalid JSON")
            manifest = []
        listed = set()
        for item in manifest:
            listed.add(item.get("path", ""))
            file_path = extract_to / item.get("path", "")
            if not file_path.is_file() or sha256(file_path) != item.get("sha256"):
                errors.append(f"Manifest mismatch: {item.get('path', '')}")
        for path in sorted(extract_to.rglob("*")):
            relative = str(path.relative_to(extract_to)).replace(os.sep, "/")
            if path.is_file() and relative != "MANIFEST.sha256.json" and relative not in listed:
                errors.append(f"File not covered by manifest: {relative}")
    if not (extract_to / "SKILL.md").is_file():
        errors.append("Extracted package is missing SKILL.md")
    return errors


def git_dirty(repo: Path) -> tuple[bool, str]:
    if not (repo / ".git").exists():
        return False, "NOT_A_GIT_REPOSITORY"
    result = subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise WorkOrderError(f"Unable to inspect repository status: {result.stderr.strip()}")
    return bool(result.stdout.strip()), result.stdout.strip()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="work_order.py", description="Deterministic JSON work-order engine.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init = subparsers.add_parser("init", help="Initialize a canonical JSON work order.")
    init.add_argument("--state", type=Path, required=True)
    init.add_argument("--id", required=True)
    init.add_argument("--title", required=True)
    init.add_argument("--objective", required=True)
    init.add_argument("--mode", choices=["PLANNING", "REVIEW", "IMPLEMENTATION", "VALIDATION", "MONITORING", "RELEASE"], required=True)
    init.add_argument("--repository", default=".")
    init.add_argument("--product-acceptance", action="store_true", help="Require approved journeys and candidate-specific evidence.")

    baseline = subparsers.add_parser("approve-baseline", help="Record explicit approval of the current product journeys.")
    baseline.add_argument("--state", type=Path, required=True)
    baseline.add_argument("--approver", required=True)
    baseline.add_argument("--approval-id", required=True)

    candidate = subparsers.add_parser("select-candidate", help="Select the full integrated Git revision for rehearsal.")
    candidate.add_argument("--state", type=Path, required=True)
    candidate.add_argument("--revision", required=True)

    schema = subparsers.add_parser("validate-schema", help="Validate the shipped JSON Schema contract.")
    schema.add_argument("--schema", type=Path, default=SCHEMA_PATH)

    for name, help_text in [("validate", "Validate canonical state."), ("check-criteria", "Check mandatory acceptance evidence."), ("status", "Generate a concise JSON status report."), ("render-markdown", "Generate readable Markdown from canonical JSON."), ("scan", "Detect placeholders, contradictions, and credentials.")]:
        command = subparsers.add_parser(name, help=help_text)
        command.add_argument("--state", type=Path, required=True)
        if name == "render-markdown":
            command.add_argument("--output", type=Path, required=True)

    advance = subparsers.add_parser("advance", help="Advance lifecycle state with invariant checks.")
    advance.add_argument("--state", type=Path, required=True)
    advance.add_argument("--to", required=True, choices=sorted(LIFECYCLE))
    advance.add_argument("--actor", default="work-order-engine")

    decision = subparsers.add_parser("record-decision", help="Persist a decision and its provenance.")
    decision.add_argument("--state", type=Path, required=True)
    decision.add_argument("--topic", required=True)
    decision.add_argument("--decision", required=True)
    decision.add_argument("--provenance", required=True)
    decision.add_argument("--decided-by", required=True)
    decision.add_argument("--supersedes", help="Id of the earlier decision on the same topic that this one replaces (the earlier entry is kept).")
    decision.add_argument("--reason", help="Why the earlier decision is being replaced; required with --supersedes.")

    approval = subparsers.add_parser("record-approval", help="Record explicit approval for a named gate.")
    approval.add_argument("--state", type=Path, required=True)
    approval.add_argument("--action", required=True, choices=sorted(GATED_ACTIONS))
    approval.add_argument("--approver", required=True)
    approval.add_argument("--approval-id", required=True)

    evidence = subparsers.add_parser("record-evidence", help="Record a criterion-specific evidence result.")
    evidence.add_argument("--state", type=Path, required=True)
    evidence.add_argument("--criterion", required=True)
    evidence.add_argument("--environment", required=True, choices=sorted(EVIDENCE_LEVELS))
    evidence.add_argument("--outcome", required=True, choices=sorted(EVIDENCE_OUTCOMES))
    evidence.add_argument("--command", dest="evidence_command", required=True)
    evidence.add_argument("--summary", required=True)
    evidence.add_argument("--revision", help="Full Git revision actually exercised; required for product acceptance.")

    exception = subparsers.add_parser("record-exception", help="Record an owner-approved unmet criterion exception.")
    exception.add_argument("--state", type=Path, required=True)
    exception.add_argument("--criterion", required=True)
    exception.add_argument("--approval-id", required=True)
    exception.add_argument("--owner", required=True)
    exception.add_argument("--reason", required=True)

    slice_update = subparsers.add_parser("update-slice", help="Update one implementation slice and preserve a change record.")
    slice_update.add_argument("--state", type=Path, required=True)
    slice_update.add_argument("--slice", required=True)
    slice_update.add_argument("--status", required=True, choices=["NOT_STARTED", "IN_PROGRESS", "COMPLETE", "BLOCKED", "INCOMPLETE"])
    slice_update.add_argument("--summary", required=True)

    action = subparsers.add_parser("check-action", help="Fail closed unless a separately gated action is approved.")
    action.add_argument("--state", type=Path, required=True)
    action.add_argument("--action", required=True, choices=sorted(GATED_ACTIONS))

    audit = subparsers.add_parser("audit-workflow", help="Audit user-visible dashboard workflows.")
    audit.add_argument("--inventory", type=Path, required=True)
    audit.add_argument("--output", type=Path, required=True)

    gap = subparsers.add_parser("check-gap-register", help="Validate the gap register produced by auditing existing software.")
    gap.add_argument("--register", type=Path, required=True)
    gap.add_argument("--output", type=Path, required=True)

    charter = subparsers.add_parser("validate-charter", help="Fail closed unless an unattended-run charter is safe and approved.")
    charter.add_argument("--charter", type=Path, required=True)
    charter.add_argument("--output", type=Path, required=True)
    charter.add_argument("--state", type=Path, help="Work-order state; checks the recorded AUTONOMY approval.")

    repository = subparsers.add_parser("audit-repository", help="Detect a dirty target repository without changing it.")
    repository.add_argument("--repository", type=Path, required=True)

    package = subparsers.add_parser("package", help="Build a ZIP-based .skill package and manifest.")
    package.add_argument("--root", type=Path, required=True)
    package.add_argument("--output", type=Path, required=True)
    package.add_argument("--manifest", type=Path, required=True)

    extracted = subparsers.add_parser("validate-package", help="Freshly extract and validate a .skill package.")
    extracted.add_argument("--package", type=Path, required=True)
    extracted.add_argument("--extract-to", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "validate-schema":
            errors = validate_schema_document(args.schema)
            if errors:
                raise WorkOrderError("; ".join(errors))
            print(f"Valid JSON Schema: {args.schema}")
            return 0
        if args.command == "init":
            if args.state.exists():
                raise WorkOrderError(f"Refusing to overwrite existing state: {args.state}")
            state = default_state(args.id, args.title, args.objective, args.mode, args.repository)
            if args.product_acceptance:
                state["request_type"] = "PRODUCT_ACCEPTANCE"
                state["product_acceptance"] = {"baselines": [], "revision": None}
            save_json(args.state, state)
            print(f"Initialized {args.state}")
            return 0
        if args.command == "audit-workflow":
            inventory = load_json(args.inventory)
            findings = audit_workflow(inventory)
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps({"findings": findings}, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            print(json.dumps({"findings": findings}, indent=2, sort_keys=True))
            return 1 if any(item["severity"] == "CRITICAL" for item in findings) else 0
        if args.command in {"check-gap-register", "validate-charter"}:
            if args.command == "check-gap-register":
                findings = check_gap_register(load_json(args.register))
            else:
                findings = validate_run_charter(load_json(args.charter), load_json(args.state) if args.state else None)
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps({"findings": findings}, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            print(json.dumps({"findings": findings}, indent=2, sort_keys=True))
            return 1 if any(item["severity"] == "CRITICAL" for item in findings) else 0
        if args.command == "audit-repository":
            dirty, detail = git_dirty(args.repository)
            print(json.dumps({"repository": str(args.repository), "status": "DIRTY" if dirty else "CLEAN", "detail": detail}, indent=2))
            return 0
        if args.command == "package":
            manifest = package_skill(args.root, args.output)
            args.manifest.parent.mkdir(parents=True, exist_ok=True)
            args.manifest.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            print(f"Packaged {args.output} ({len(manifest)} files)")
            return 0
        if args.command == "validate-package":
            errors = validate_package(args.package, args.extract_to)
            if errors:
                raise WorkOrderError("; ".join(errors))
            print(f"Validated fresh extraction: {args.extract_to}")
            return 0

        state = load_json(args.state)
        if product_order(state) and args.command in {
            "approve-baseline", "select-candidate", "record-evidence", "record-exception",
            "check-criteria", "advance",
        }:
            errors = validate_structure(state)
            if errors:
                raise WorkOrderError("; ".join(errors))
            if (args.command in {"approve-baseline", "select-candidate", "record-evidence", "record-exception"}
                    and state["lifecycle_status"] in {"COMPLETE", "APPROVED_EXCEPTION"}):
                raise WorkOrderError("A closed product acceptance order is immutable; start a new acceptance order")
        if args.command in {"approve-baseline", "select-candidate"}:
            if not product_order(state):
                raise WorkOrderError("This command requires a product acceptance order")
            product = state["product_acceptance"]
            if args.command == "approve-baseline":
                criteria = state["acceptance_criteria"]
                if not any(c["mandatory"] for c in criteria):
                    raise WorkOrderError("Baseline needs at least one mandatory journey")
                if not args.approver.strip() or not args.approval_id.strip() or scan_secrets(vars(args)):
                    raise WorkOrderError("Provide a nonblank, non-sensitive approver and approval ID")
                if any(b.get("approval_id") == args.approval_id for b in product["baselines"]):
                    raise WorkOrderError("Approval ID already used; retain the original approval")
                product["baselines"].append({"approval_id": args.approval_id, "approver": args.approver,
                                             "criteria": copy.deepcopy(criteria), "recorded_at": now()})
                append_change(state, "Recorded product journey baseline " + args.approval_id, args.approver)
            else:
                blockers = product_blockers(state, require_candidate=False)
                if blockers or not valid_revision(args.revision):
                    raise WorkOrderError("; ".join(blockers) or "Expected a full lowercase Git revision")
                product["revision"] = args.revision
                append_change(state, "Selected integrated candidate " + args.revision)
            save_json(args.state, state)
            return 0
        if args.command == "validate":
            errors = validate_state(state)
            if errors:
                raise WorkOrderError("; ".join(errors))
            print(f"Valid: {args.state}")
            return 0
        if args.command == "check-criteria":
            unmet = mandatory_unmet(state, permit_exceptions=False)
            print(json.dumps({"mandatory_unmet": unmet}, indent=2))
            if unmet:
                raise WorkOrderError("Mandatory criteria lack sufficient PASS evidence: " + ", ".join(unmet))
            return 0
        if args.command == "status":
            print(json.dumps(status_report(state), indent=2, sort_keys=True))
            return 0
        if args.command == "render-markdown":
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(render_markdown(state), encoding="utf-8")
            print(f"Rendered {args.output}")
            return 0
        if args.command == "scan":
            report = {"placeholders": placeholder_findings(state), "contradictions": contradiction_findings(state), "secrets": scan_secrets(state)}
            print(json.dumps(report, indent=2, sort_keys=True))
            if any(report.values()):
                raise WorkOrderError("Unsafe or unresolved canonical state detected")
            return 0
        if args.command == "check-action":
            require_action_approval(state, args.action)
            print(f"Approved action: {args.action}")
            return 0
        if args.command == "advance":
            check_transition(state, args.to)
            state["lifecycle_status"] = args.to
            if args.to == "COMPLETE":
                state["final_completion_decision"] = "COMPLETE"
            elif args.to == "APPROVED_EXCEPTION":
                state["final_completion_decision"] = "APPROVED_EXCEPTION"
            append_change(state, f"Lifecycle advanced to {args.to}.", args.actor)
            save_json(args.state, state)
            print(f"Advanced {args.state} to {args.to}")
            return 0
        if args.command == "record-decision":
            entry = {"id": f"D{len(state['decisions']) + 1}", "topic": args.topic, "decision": args.decision, "provenance": args.provenance, "decided_by": args.decided_by, "timestamp": now()}
            if args.supersedes:
                entry["supersedes"] = args.supersedes
                entry["reason"] = args.reason or ""
            if scan_secrets(entry):
                raise WorkOrderError("Refusing credential-like decision content")
            if args.topic == "decision-mode" and args.decision.strip().lower().startswith("autopilot"):
                require_action_approval(state, "AUTONOMY")
            state["decisions"].append(entry)
            contradictions = contradiction_findings(state)
            supersession = supersession_findings(state)
            if contradictions or supersession:
                state["decisions"].pop()
                if supersession:
                    raise WorkOrderError("Refusing invalid supersession: " + "; ".join(supersession))
                raise WorkOrderError("Refusing contradictory decision for topic(s): " + ", ".join(contradictions) + ". To reverse a decision, pass --supersedes <id> --reason <why>.")
            append_change(state, f"Recorded decision {entry['id']}.")
            save_json(args.state, state)
            print(f"Recorded decision {entry['id']}")
            return 0
        if args.command == "record-approval":
            entry = {"id": args.approval_id, "action": args.action, "status": "APPROVED", "approver": args.approver, "timestamp": now()}
            if scan_secrets(entry):
                raise WorkOrderError("Refusing credential-like approval content")
            state["approval_gates"] = [item for item in state["approval_gates"] if item.get("action") != args.action]
            state["approval_gates"].append(entry)
            append_change(state, f"Recorded approval {args.approval_id} for {args.action}.")
            save_json(args.state, state)
            print(f"Recorded approval {args.approval_id}")
            return 0
        if args.command == "record-evidence":
            if args.criterion not in {item.get("id") for item in state["acceptance_criteria"]}:
                raise WorkOrderError(f"Unknown acceptance criterion: {args.criterion}")
            entry = {"id": f"E{len(state['evidence_records']) + 1}", "criterion_id": args.criterion, "environment": args.environment, "outcome": args.outcome, "command": args.evidence_command, "summary": args.summary, "recorded_at": now()}
            if product_order(state):
                blockers = product_blockers(state)
                if blockers or args.revision != state["product_acceptance"]["revision"]:
                    raise WorkOrderError("; ".join(blockers) or "Evidence revision must match the selected candidate")
                entry.update(revision=args.revision, baseline_id=approved_baseline(state)["approval_id"])
            elif args.revision:
                raise WorkOrderError("--revision requires a product acceptance order")
            if scan_secrets(entry):
                raise WorkOrderError("Refusing credential-like evidence content")
            state["evidence_records"].append(entry)
            append_change(state, f"Recorded evidence {entry['id']} for {args.criterion}.")
            save_json(args.state, state)
            print(f"Recorded evidence {entry['id']}")
            return 0
        if args.command == "update-slice":
            matching = [item for item in state["implementation_slices"] if item.get("id") == args.slice]
            if len(matching) != 1:
                raise WorkOrderError(f"Expected exactly one implementation slice with id: {args.slice}")
            matching[0]["status"] = args.status
            matching[0]["summary"] = args.summary
            matching[0]["updated_at"] = now()
            append_change(state, f"Updated implementation slice {args.slice} to {args.status}.")
            save_json(args.state, state)
            print(f"Updated implementation slice {args.slice}")
            return 0
        if args.command == "record-exception":
            if args.criterion not in {item.get("id") for item in state["acceptance_criteria"]}:
                raise WorkOrderError(f"Unknown acceptance criterion: {args.criterion}")
            entry = {"criterion_id": args.criterion, "approval_id": args.approval_id, "owner": args.owner, "owner_approval": True, "reason": args.reason, "timestamp": now()}
            if product_order(state):
                blockers = product_blockers(state)
                if blockers:
                    raise WorkOrderError("; ".join(blockers))
                entry.update(revision=state["product_acceptance"]["revision"], baseline_id=approved_baseline(state)["approval_id"])
            if scan_secrets(entry):
                raise WorkOrderError("Refusing credential-like exception content")
            state["approved_exceptions"] = [item for item in state["approved_exceptions"] if item.get("criterion_id") != args.criterion]
            state["approved_exceptions"].append(entry)
            append_change(state, f"Recorded approved exception for {args.criterion}.")
            save_json(args.state, state)
            print(f"Recorded approved exception for {args.criterion}")
            return 0
        raise WorkOrderError(f"Unsupported command: {args.command}")
    except WorkOrderError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
