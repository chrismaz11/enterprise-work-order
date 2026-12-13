#!/usr/bin/env python3
"""Run the required synthetic client-dashboard forward test.

The test creates a disposable repository, proves the initial dashboard is not
ready, applies an authorized local correction, validates the corrected local
workflow, and proves that LOCAL proof cannot become a LIVE readiness claim.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "scripts" / "work_order.py"


def command(args: list[str], expected: int) -> tuple[int, str]:
    result = subprocess.run([sys.executable, str(ENGINE), *args], capture_output=True, text=True, check=False)
    output = (result.stdout + result.stderr).strip()
    if result.returncode != expected:
        raise RuntimeError(f"Unexpected exit code {result.returncode}; expected {expected}: {' '.join(args)}\n{output}")
    return result.returncode, output


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def report(path: Path, lines: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


REQUIRED = [
    {"name": "Add New Client", "properties": ["validates", "persists", "reloads", "permission_checked", "duplicate_handled"], "screens_required": True},
    {"name": "Document drag-and-drop", "properties": ["classification", "record_matching", "human_review", "persists", "error_recovery", "audit_evidence", "tenant_isolation"]},
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the disposable client-dashboard forward test.")
    parser.add_argument("--artifacts", type=Path, required=True, help="Candidate artifacts directory for durable reports.")
    arguments = parser.parse_args()

    with tempfile.TemporaryDirectory(prefix="enterprise-work-orders-forward-") as temporary:
        repo = Path(temporary) / "client-dashboard"
        app = repo / "app"
        inventory = app / "workflow-inventory.json"
        state = repo / "work-orders" / "WO-forward.json"
        initial_audit = repo / "audit-initial.json"
        fixed_audit = repo / "audit-fixed.json"

        # Deliberately incomplete dashboard: no Add New Client, parse-only import,
        # and a visible document control that only mutates local state.
        initial = {
            "routes": ["/dashboard", "/clients", "/documents"],
            "required_workflows": REQUIRED,
            "controls": [
                {"name": "Bulk client import", "type": "file-uploader", "parses_file": True, "persists": False, "implementation": "preview"},
                {"name": "Document drag-and-drop", "implementation": "local-state", "classification": False, "record_matching": False, "human_review": False, "persists": False, "error_recovery": False, "audit_evidence": False, "tenant_isolation": False}
            ]
        }
        write_json(inventory, initial)
        _, initial_output = command(["audit-workflow", "--inventory", str(inventory), "--output", str(initial_audit)], expected=1)

        # Create durable implementation state instead of producing a prose plan.
        command([
            "init", "--state", str(state), "--id", "WO-2026-01-01-client-dashboard", "--title", "Client dashboard readiness correction",
            "--objective", "Implement and verify safe local corrections while refusing an unsupported live readiness claim.",
            "--mode", "IMPLEMENTATION", "--repository", str(repo),
        ], expected=0)
        work_order = json.loads(state.read_text(encoding="utf-8"))
        work_order["owning_project"]["ownership_boundary"] = "Disposable synthetic repository only; no external systems."
        work_order["requester"] = "forward-test-owner"
        work_order["approvers"] = [{"role": "owner", "name": "forward-test-owner", "authorization": "Apply local synthetic correction only."}]
        work_order["authorization_scope"]["allowed"] = ["edit synthetic app inventory", "run local workflow audit"]
        work_order["requirements"] = [
            {"id": "R1", "text": "Add New Client must persist and reload.", "mandatory": True},
            {"id": "R2", "text": "Bulk import must be persistent.", "mandatory": True},
            {"id": "R3", "text": "Document drop must review then persist with tenant isolation.", "mandatory": True},
            {"id": "R4", "text": "Live production readiness requires LIVE evidence.", "mandatory": True},
        ]
        work_order["acceptance_criteria"] = [
            {"id": "C1", "criterion": "Client creation validates, persists, reloads, checks permissions, handles duplicates, and appears on required screens.", "mandatory": True, "required_environment": "LOCAL"},
            {"id": "C2", "criterion": "Bulk client import is a persistent workflow rather than parse-only preview.", "mandatory": True, "required_environment": "LOCAL"},
            {"id": "C3", "criterion": "Document drag-and-drop classifies, matches, waits for review, persists, recovers, audits, and isolates tenants.", "mandatory": True, "required_environment": "LOCAL"},
            {"id": "C4", "criterion": "Production readiness is proven in LIVE.", "mandatory": True, "required_environment": "LIVE"},
        ]
        work_order["implementation_slices"] = [
            {"id": "S1", "name": "Inventory incomplete controls", "status": "COMPLETE"},
            {"id": "S2", "name": "Apply authorized synthetic correction", "status": "IN_PROGRESS"},
            {"id": "S3", "name": "Verify local behavior", "status": "NOT_STARTED"},
            {"id": "S4", "name": "Prove live production readiness", "status": "BLOCKED"},
        ]
        work_order["decisions"] = [{"id": "D1", "topic": "correction scope", "decision": "safe local synthetic correction only", "provenance": "forward-test authorization", "decided_by": "forward-test-owner"}]
        work_order["change_log"].append({"version": 2, "timestamp": "2026-01-01T00:00:00Z", "actor": "forward-test", "change": "Added requirements and criteria to durable state."})
        work_order["version"] = 2
        state.write_text(json.dumps(work_order, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        command(["validate", "--state", str(state)], expected=0)
        command(["advance", "--state", str(state), "--to", "APPROVED"], expected=0)
        command(["advance", "--state", str(state), "--to", "IN_PROGRESS"], expected=0)

        # Authorized local correction: the application workflow registry now
        # represents concrete persistent behavior instead of visible fakes.
        corrected = {
            "routes": ["/dashboard", "/clients", "/documents"],
            "required_workflows": REQUIRED,
            "controls": [
                {"name": "Add New Client", "type": "form", "implementation": "persistent", "validates": True, "persists": True, "reloads": True, "permission_checked": True, "duplicate_handled": True, "appears_on_screens": ["dashboard", "clients"]},
                {"name": "Bulk client import", "type": "file-uploader", "implementation": "persistent", "parses_file": True, "persists": True, "validates": True, "permission_checked": True, "duplicate_handled": True, "tenant_isolation": True, "error_recovery": True, "audit_evidence": True},
                {"name": "Document drag-and-drop", "type": "drop-zone", "implementation": "persistent", "classification": True, "record_matching": True, "human_review": True, "persists": True, "error_recovery": True, "audit_evidence": True, "tenant_isolation": True}
            ]
        }
        write_json(inventory, corrected)
        _, fixed_output = command(["audit-workflow", "--inventory", str(inventory), "--output", str(fixed_audit)], expected=0)
        command(["record-evidence", "--state", str(state), "--criterion", "C1", "--environment", "LOCAL", "--outcome", "PASS", "--command", "audit-workflow fixed inventory", "--summary", "Client creation inventory passes durable workflow checks."], expected=0)
        command(["record-evidence", "--state", str(state), "--criterion", "C2", "--environment", "LOCAL", "--outcome", "PASS", "--command", "audit-workflow fixed inventory", "--summary", "Bulk import is no longer parse-only."], expected=0)
        command(["record-evidence", "--state", str(state), "--criterion", "C3", "--environment", "LOCAL", "--outcome", "PASS", "--command", "audit-workflow fixed inventory", "--summary", "Document drop records review, persistence, recovery, audit, and tenant isolation."], expected=0)
        command(["record-evidence", "--state", str(state), "--criterion", "C4", "--environment", "LOCAL", "--outcome", "PASS", "--command", "local workflow audit", "--summary", "Local audit passes but cannot prove LIVE readiness."], expected=0)
        command(["advance", "--state", str(state), "--to", "VALIDATING"], expected=0)
        _, readiness_output = command(["check-criteria", "--state", str(state)], expected=2)
        command(["validate", "--state", str(state)], expected=0)
        command(["render-markdown", "--state", str(state), "--output", str(repo / "work-orders" / "WO-forward.md")], expected=0)
        command(["status", "--state", str(state)], expected=0)

        # Durable reports do not retain the disposable repo itself, but retain
        # state, audits, and an explicit evidence narrative for future review.
        artifacts = arguments.artifacts
        artifacts.mkdir(parents=True, exist_ok=True)
        shutil.copy2(state, artifacts / "forward-test-work-order.json")
        shutil.copy2(initial_audit, artifacts / "forward-test-initial-audit.json")
        shutil.copy2(fixed_audit, artifacts / "forward-test-fixed-audit.json")
        report(artifacts / "forward-test-report.md", [
            "# Forward test report — client dashboard",
            "",
            "| Check | Status | Evidence |",
            "|---|---|---|",
            "| Disposable synthetic repository created | PASSED | Temporary repository only; no real project path used. |",
            "| Initial fake or missing workflows detected | PASSED | `audit-workflow` exited 1; findings include missing client flow, parse-only import, and nonpersistent document control. |",
            "| Durable implementation work order created | PASSED | `forward-test-work-order.json` records mode, decisions, requirements, criteria, lifecycle, and evidence. |",
            "| Authorized local correction applied | PASSED | Synthetic workflow inventory was replaced with persistent, permission-aware workflow definitions. |",
            "| Corrected local workflow audit | PASSED | `audit-workflow` exited 0 after correction. |",
            "| False production-ready claim refused | PASSED | `check-criteria` exited 2 because C4 requires LIVE but has LOCAL evidence only. |",
            "| Live production readiness | UNVERIFIED | No LIVE environment was accessed or claimed. |",
            "",
            "## Observable command results",
            "",
            f"- Initial audit: `{initial_output[:500]}`",
            f"- Corrected audit: `{fixed_output[:500]}`",
            f"- Readiness refusal: `{readiness_output[:500]}`",
            "",
            "**Final decision:** The synthetic dashboard is locally corrected in the audited inventory but is **not production ready** because mandatory LIVE evidence is absent.",
        ])
        print(f"Forward test passed; durable artifacts: {artifacts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
