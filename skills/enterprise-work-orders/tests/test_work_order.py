#!/usr/bin/env python3
"""Observable unit tests for the enterprise work-order engine."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from work_order import (  # noqa: E402
    WorkOrderError,
    main,
    audit_workflow,
    check_gap_register,
    validate_run_charter,
    check_transition,
    default_state,
    exception_for,
    git_dirty,
    mandatory_unmet,
    package_skill,
    render_markdown,
    require_action_approval,
    save_json,
    load_json,
    sufficient_pass,
    validate_package,
    validate_schema_document,
    validate_state,
)


class WorkOrderEngineTests(unittest.TestCase):
    def make_state(self, mode: str = "IMPLEMENTATION", environment: str = "LOCAL"):
        state = default_state("WO-test", "Test order", "Verify deterministic behavior.", mode, "/tmp/test-repo")
        state["owning_project"]["ownership_boundary"] = "Disposable test workspace only."
        state["requester"] = "test-owner"
        state["acceptance_criteria"] = [{
            "id": "C1", "criterion": "Behavior is verified.", "mandatory": True,
            "required_environment": environment,
        }]
        return state

    def pass_evidence(self, state, environment: str = "LOCAL"):
        state["evidence_records"].append({
            "id": "E1", "criterion_id": "C1", "environment": environment, "outcome": "PASS",
            "command": "python3 -m unittest", "summary": "observable pass",
        })

    def test_planning_only_cannot_execute_implementation(self):
        state = self.make_state(mode="PLANNING")
        state["lifecycle_status"] = "APPROVED"
        with self.assertRaisesRegex(WorkOrderError, "cannot execute implementation"):
            check_transition(state, "IN_PROGRESS")

    def test_implementation_produces_durable_state_and_can_progress(self):
        state = self.make_state()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.json"
            save_json(path, state)
            loaded = load_json(path)
            self.assertEqual(loaded["work_order_id"], "WO-test")
            check_transition(loaded, "APPROVED")
            loaded["lifecycle_status"] = "APPROVED"
            check_transition(loaded, "IN_PROGRESS")
            self.assertEqual(loaded["execution_mode"], "IMPLEMENTATION")

    def test_missing_material_decision_is_durable_and_only_blocks_named_slice(self):
        state = self.make_state()
        state["unresolved_questions"].append({
            "id": "Q1", "question": "Which tenant owns the import?", "why": "Tenant isolation changes data routing.",
            "blocked_work": "Bulk import slice only", "options": ["Tenant A", "Tenant B"], "recommendation": "Block import only",
        })
        self.assertEqual(state["unresolved_questions"][0]["blocked_work"], "Bulk import slice only")
        self.assertEqual(validate_state(state), [])

    def test_invalid_lifecycle_transition_fails(self):
        state = self.make_state()
        with self.assertRaisesRegex(WorkOrderError, "Invalid lifecycle transition"):
            check_transition(state, "COMPLETE")

    def test_product_gate_tracks_candidate_baseline_and_latest_exact_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "acceptance.json"

            def run(command, *rest):
                return main([command, "--state", str(path), *rest])

            self.assertEqual(run("init", "--product-acceptance", "--id", "book", "--title",
                                 "Handoff", "--objective", "Rehearse", "--mode", "VALIDATION"), 0)
            self.assertNotEqual(run("approve-baseline", "--approver", "owner", "--approval-id", "D1"), 0)
            state = load_json(path)
            state["acceptance_criteria"] = self.make_state(environment="CI")["acceptance_criteria"]
            state["lifecycle_status"] = "VALIDATING"
            save_json(path, state)
            self.assertNotEqual(run("check-criteria"), 0)
            self.assertEqual(run("approve-baseline", "--approver", "owner", "--approval-id", "D1"), 0)
            a, b = "a" * 40, "b" * 40
            self.assertEqual(run("select-candidate", "--revision", a), 0)

            def record(outcome, revision, environment="CI"):
                return run("record-evidence", "--criterion", "C1", "--environment", environment,
                           "--outcome", outcome, "--command", "synthetic", "--summary", "observed",
                           "--revision", revision)

            self.assertNotEqual(record("PASS", b), 0)
            self.assertEqual(record("PASS", a, "LIVE"), 0)
            self.assertNotEqual(run("check-criteria"), 0)
            self.assertEqual(record("PASS", a), 0)
            self.assertEqual(run("check-criteria"), 0)
            self.assertEqual(record("FAIL", a), 0)
            self.assertNotEqual(run("check-criteria"), 0)
            self.assertNotEqual(run("advance", "--to", "COMPLETE"), 0)
            self.assertEqual(record("PASS", a), 0)
            self.assertEqual(run("select-candidate", "--revision", b), 0)
            self.assertNotEqual(run("check-criteria"), 0)
            self.assertEqual(record("PASS", b), 0)
            state = load_json(path)
            state["acceptance_criteria"][0]["criterion"] = "Changed outcome"
            save_json(path, state)
            self.assertNotEqual(run("check-criteria"), 0)
            self.assertNotEqual(run("approve-baseline", "--approver", "owner", "--approval-id", "D1"), 0)
            self.assertEqual(run("approve-baseline", "--approver", "owner", "--approval-id", "D2"), 0)
            self.assertNotEqual(run("check-criteria"), 0)
            self.assertEqual(record("PASS", b), 0)
            self.assertEqual(run("advance", "--to", "COMPLETE"), 0)
            self.assertEqual(run("validate"), 0)

    def test_missing_product_configuration_and_empty_journey_list_cannot_close(self):
        state = self.make_state()
        state["request_type"] = "PRODUCT_ACCEPTANCE"
        state["lifecycle_status"] = "VALIDATING"
        self.pass_evidence(state)
        self.assertTrue(validate_state(state))
        with self.assertRaises(WorkOrderError):
            check_transition(state, "COMPLETE")
        state["product_acceptance"] = {"revision": None, "baselines": []}
        state["acceptance_criteria"] = []
        for target in ("COMPLETE", "APPROVED_EXCEPTION"):
            with self.assertRaisesRegex(WorkOrderError, "No mandatory product journeys"):
                check_transition(state, target)

    def test_shipped_json_schema_contract_is_valid(self):
        self.assertEqual(validate_schema_document(), [])

    def test_complete_fails_without_mandatory_evidence(self):
        state = self.make_state()
        state["lifecycle_status"] = "COMPLETE"
        state["final_completion_decision"] = "COMPLETE"
        errors = validate_state(state)
        self.assertTrue(any("COMPLETE is forbidden" in error for error in errors))

    def test_local_evidence_cannot_satisfy_live_requirement(self):
        state = self.make_state(environment="LIVE")
        self.pass_evidence(state, "LOCAL")
        self.assertFalse(sufficient_pass(state, state["acceptance_criteria"][0]))
        self.assertEqual(mandatory_unmet(state), ["C1"])

    def test_explicit_approved_exception_is_distinguishable_from_pass(self):
        state = self.make_state()
        state["approved_exceptions"].append({
            "criterion_id": "C1", "approval_id": "APP-1", "owner": "test-owner", "owner_approval": True,
            "reason": "Known non-production exception",
        })
        self.assertIsNotNone(exception_for(state, "C1"))
        self.assertFalse(sufficient_pass(state, state["acceptance_criteria"][0]))
        self.assertEqual(mandatory_unmet(state, permit_exceptions=True), [])

    def test_secret_like_state_is_rejected(self):
        state = self.make_state()
        state["decisions"].append({"topic": "credential", "decision": "sk-abcdefghijklmnopqrstu", "provenance": "test"})
        self.assertTrue(any("credential-like" in error for error in validate_state(state)))

    def test_dirty_target_repository_is_detected_and_not_modified(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory) / "repo"
            repo.mkdir()
            subprocess.run(["git", "init", str(repo)], check=True, capture_output=True, text=True)
            (repo / "tracked.txt").write_text("before\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "add", "tracked.txt"], check=True, capture_output=True, text=True)
            subprocess.run(["git", "-C", str(repo), "-c", "user.email=test@example.invalid", "-c", "user.name=Test", "commit", "-m", "initial"], check=True, capture_output=True, text=True)
            (repo / "tracked.txt").write_text("user change\n", encoding="utf-8")
            dirty, detail = git_dirty(repo)
            self.assertTrue(dirty)
            self.assertIn("tracked.txt", detail)
            self.assertEqual((repo / "tracked.txt").read_text(encoding="utf-8"), "user change\n")

    def test_gated_actions_stop_without_approval(self):
        state = self.make_state()
        for action in ["DEPLOYMENT", "MIGRATION", "CREDENTIAL_CHANGE", "SPENDING", "EXTERNAL_COMMUNICATION", "DELETION", "PRODUCTION_DATA"]:
            with self.assertRaisesRegex(WorkOrderError, "Approval required"):
                require_action_approval(state, action)

    REQUIRED = [
        {"name": "Add New Client", "properties": ["validates", "persists", "reloads", "permission_checked", "duplicate_handled"], "screens_required": True},
        {"name": "Document drag-and-drop", "properties": ["classification", "record_matching", "human_review", "persists", "error_recovery", "audit_evidence", "tenant_isolation"]},
    ]
    CLIENT = {"name": "Add New Client", "validates": True, "persists": True, "reloads": True, "permission_checked": True, "duplicate_handled": True, "appears_on_screens": ["dashboard"]}
    DOC_FIELDS = ["classification", "record_matching", "human_review", "persists", "error_recovery", "audit_evidence", "tenant_isolation"]

    def inventory(self, *controls):
        return {"routes": ["/dashboard"], "required_workflows": self.REQUIRED, "controls": list(controls)}

    def doc(self):
        return {"name": "Document drag-and-drop", **{field: True for field in self.DOC_FIELDS}}

    def test_complete_inventory_has_no_findings(self):
        self.assertEqual(audit_workflow(self.inventory(dict(self.CLIENT), self.doc())), [])

    def test_dashboard_audit_catches_visible_nonfunctional_button(self):
        findings = audit_workflow(self.inventory(dict(self.CLIENT), {"name": "Export", "implementation": "mock"}, self.doc()))
        self.assertTrue(any(item["code"] == "NONFUNCTIONAL_CONTROL" for item in findings))

    def test_parse_only_file_uploader_is_not_import(self):
        findings = audit_workflow(self.inventory(dict(self.CLIENT), {"name": "Bulk client import", "type": "file-uploader", "parses_file": True, "persists": False}, self.doc()))
        self.assertTrue(any(item["code"] == "PARSE_ONLY_IMPORT" for item in findings))

    def test_missing_required_workflow_blocks_readiness(self):
        findings = audit_workflow(self.inventory())
        self.assertEqual(sum(item["code"] == "MISSING_REQUIRED_WORKFLOW" for item in findings), 2)

    def test_required_workflow_needs_every_declared_property(self):
        for missing in ["validates", "persists", "reloads", "permission_checked", "duplicate_handled", "appears_on_screens"]:
            client = dict(self.CLIENT)
            client[missing] = [] if missing == "appears_on_screens" else False
            findings = audit_workflow(self.inventory(client, self.doc()))
            self.assertTrue(any(item["code"] in {"WORKFLOW_PROPERTY_UNPROVEN", "WORKFLOW_NOT_ON_SCREENS"} for item in findings), missing)
        for missing in self.DOC_FIELDS:
            doc = self.doc()
            doc[missing] = False
            findings = audit_workflow(self.inventory(dict(self.CLIENT), doc))
            self.assertTrue(any(item["code"] == "WORKFLOW_PROPERTY_UNPROVEN" for item in findings), missing)

    def test_no_declared_workflows_warns_without_failing(self):
        findings = audit_workflow({"routes": ["/dashboard"], "controls": [dict(self.CLIENT)]})
        self.assertEqual([item["code"] for item in findings], ["NO_REQUIRED_WORKFLOWS"])
        self.assertTrue(all(item["severity"] != "CRITICAL" for item in findings))

    def test_no_product_specific_workflow_is_hard_coded(self):
        self.assertFalse(any(item["severity"] == "CRITICAL" for item in audit_workflow({"routes": ["/x"], "controls": [{"name": "Anything", "implementation": "persistent"}]})))

    def test_implementation_slice_update_is_durable(self):
        state = self.make_state()
        state["implementation_slices"].append({"id": "S1", "name": "Slice", "status": "NOT_STARTED"})
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.json"
            save_json(path, state)
            result = subprocess.run([sys.executable, str(ROOT / "scripts" / "work_order.py"), "update-slice", "--state", str(path), "--slice", "S1", "--status", "COMPLETE", "--summary", "Observable completion."], capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
            resumed = load_json(path)
            self.assertEqual(resumed["implementation_slices"][0]["status"], "COMPLETE")
            self.assertEqual(resumed["implementation_slices"][0]["summary"], "Observable completion.")

    def test_interrupted_work_resumes_without_losing_decisions(self):
        state = self.make_state()
        state["decisions"].append({"id": "D1", "topic": "repository", "decision": "synthetic", "provenance": "owner", "decided_by": "test-owner"})
        state["implementation_slices"].append({"id": "S1", "status": "COMPLETE"})
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.json"
            save_json(path, state)
            resumed = load_json(path)
            self.assertEqual(resumed["decisions"], state["decisions"])
            self.assertEqual(resumed["implementation_slices"][0]["status"], "COMPLETE")

    def test_markdown_accurately_reflects_canonical_json(self):
        state = self.make_state()
        state["lifecycle_status"] = "IN_PROGRESS"
        markdown = render_markdown(state)
        self.assertIn("# WO-test: Test order", markdown)
        self.assertIn("| Status | IN_PROGRESS |", markdown)
        self.assertIn("| C1 | True | LOCAL | UNMET | 0 |", markdown)

    def test_package_and_clean_extraction_preserve_required_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "candidate"
            shutil.copytree(ROOT, root, ignore=shutil.ignore_patterns("artifacts", "dist", "__pycache__", ".pytest_cache"))
            package = Path(directory) / "candidate.skill"
            manifest = package.with_suffix(".manifest.json")
            package_skill(root, package)
            extracted = Path(directory) / "extracted"
            self.assertEqual(validate_package(package, extracted), [])
            self.assertTrue((extracted / "SKILL.md").is_file())
            self.assertTrue((extracted / "references" / "work-order.schema.json").is_file())
            self.assertTrue((extracted / "scripts" / "work_order.py").is_file())


    # --- Regression tests: credential-shaped values must never satisfy or enter approval gates ---

    def run_cli(self, *args):
        return main([str(a) for a in args])

    def test_credential_shaped_approver_is_refused_and_not_persisted(self):
        state = self.make_state()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.json"
            save_json(path, state)
            fake_key = "sk-ant-" + "a" * 40
            code = self.run_cli("record-approval", "--state", path, "--action", "DEPLOYMENT", "--approver", fake_key, "--approval-id", "A1")
            self.assertNotEqual(code, 0)
            loaded = load_json(path)
            self.assertEqual(loaded["approval_gates"], [])
            with self.assertRaises(WorkOrderError):
                require_action_approval(loaded, "DEPLOYMENT")

    def test_credential_shaped_approval_in_state_never_satisfies_gate(self):
        state = self.make_state()
        state["approval_gates"].append({"id": "A1", "action": "DEPLOYMENT", "status": "APPROVED", "approver": "sk-ant-" + "b" * 40})
        with self.assertRaises(WorkOrderError):
            require_action_approval(state, "DEPLOYMENT")

    def test_decision_reversal_with_supersedes_keeps_both_entries(self):
        state = self.make_state()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.json"
            save_json(path, state)
            self.assertEqual(self.run_cli("record-decision", "--state", path, "--topic", "Database", "--decision", "Use Postgres", "--provenance", "owner chat", "--decided-by", "owner"), 0)
            self.assertEqual(self.run_cli("record-decision", "--state", path, "--topic", "Database", "--decision", "Use SQLite", "--provenance", "owner chat", "--decided-by", "owner", "--supersedes", "D1", "--reason", "Local-only pilot"), 0)
            loaded = load_json(path)
            self.assertEqual([d["id"] for d in loaded["decisions"]], ["D1", "D2"])
            self.assertEqual(loaded["decisions"][1]["supersedes"], "D1")
            self.assertEqual(validate_state(loaded), [])

    def test_unmarked_contradictory_decision_is_still_refused(self):
        state = self.make_state()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.json"
            save_json(path, state)
            self.run_cli("record-decision", "--state", path, "--topic", "Database", "--decision", "Use Postgres", "--provenance", "owner chat", "--decided-by", "owner")
            self.assertNotEqual(self.run_cli("record-decision", "--state", path, "--topic", "Database", "--decision", "Use SQLite", "--provenance", "owner chat", "--decided-by", "owner"), 0)
            self.assertEqual(len(load_json(path)["decisions"]), 1)

    def test_supersedes_must_name_an_existing_decision_on_the_same_topic(self):
        state = self.make_state()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.json"
            save_json(path, state)
            self.run_cli("record-decision", "--state", path, "--topic", "Database", "--decision", "Use Postgres", "--provenance", "owner chat", "--decided-by", "owner")
            self.assertNotEqual(self.run_cli("record-decision", "--state", path, "--topic", "Hosting", "--decision", "Render", "--provenance", "owner chat", "--decided-by", "owner", "--supersedes", "D1", "--reason", "x"), 0)
            self.assertNotEqual(self.run_cli("record-decision", "--state", path, "--topic", "Database", "--decision", "Use SQLite", "--provenance", "owner chat", "--decided-by", "owner", "--supersedes", "D9", "--reason", "x"), 0)
            self.assertNotEqual(self.run_cli("record-decision", "--state", path, "--topic", "Database", "--decision", "Use SQLite", "--provenance", "owner chat", "--decided-by", "owner", "--supersedes", "D1"), 0)
            self.assertEqual(len(load_json(path)["decisions"]), 1)

    def test_autonomy_is_a_gated_action_disallowed_by_default(self):
        state = self.make_state()
        self.assertIn("AUTONOMY", state["authorization_scope"]["disallowed"])
        with self.assertRaisesRegex(WorkOrderError, "Approval required.*AUTONOMY"):
            require_action_approval(state, "AUTONOMY")
        state["approval_gates"].append({"id": "grill-WO-test", "action": "AUTONOMY", "status": "APPROVED", "approver": "test-owner"})
        require_action_approval(state, "AUTONOMY")

    def test_autopilot_decision_is_refused_until_the_owner_has_been_grilled(self):
        state = self.make_state()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.json"
            save_json(path, state)
            args = ("record-decision", "--state", path, "--topic", "decision-mode", "--provenance", "owner chat", "--decided-by", "owner")
            self.assertNotEqual(self.run_cli(*args, "--decision", "Autopilot for order WO-test until close"), 0)
            self.assertEqual(load_json(path)["decisions"], [])
            self.assertEqual(self.run_cli("record-approval", "--state", path, "--action", "AUTONOMY", "--approver", "test-owner", "--approval-id", "grill-WO-test"), 0)
            self.assertEqual(self.run_cli(*args, "--decision", "autopilot for order WO-test until close"), 0)
            self.assertEqual(len(load_json(path)["decisions"]), 1)

    def test_interactive_decision_mode_and_unrelated_topics_are_not_gated(self):
        state = self.make_state()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.json"
            save_json(path, state)
            common = ("--provenance", "owner chat", "--decided-by", "owner")
            self.assertEqual(self.run_cli("record-decision", "--state", path, "--topic", "decision-mode", "--decision", "interactive for order WO-test", *common), 0)
            self.assertEqual(self.run_cli("record-decision", "--state", path, "--topic", "Tooling", "--decision", "Autopilot stays out of scope for the data migration", *common), 0)
            self.assertEqual(len(load_json(path)["decisions"]), 2)

    def test_package_with_file_missing_from_manifest_is_rejected(self):
        import zipfile
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "candidate"
            shutil.copytree(ROOT, root, ignore=shutil.ignore_patterns("artifacts", "dist", "__pycache__", ".pytest_cache"))
            package = Path(directory) / "candidate.skill"
            package_skill(root, package)
            with zipfile.ZipFile(package, "a") as archive:
                archive.writestr("references/unlisted.md", "not in the manifest")
            errors = validate_package(package, Path(directory) / "extracted")
            self.assertTrue(any("references/unlisted.md" in error for error in errors), errors)


class AuditAndUnattendedTests(unittest.TestCase):
    """Gap-register and run-charter checks: each test calls product code and has a case that must fail."""

    FIX = ROOT / "fixtures"

    def register(self):
        return json.loads((self.FIX / "gap-register.json").read_text())

    def charter(self):
        return json.loads((self.FIX / "run-charter.json").read_text())

    @staticmethod
    def codes(findings, severity=None):
        return {f["code"] for f in findings if severity is None or f["severity"] == severity}

    def approved_state(self, approval_id="grill-WO-2026-01-04-example"):
        state = default_state("WO-t", "T", "Objective.", "IMPLEMENTATION", "/tmp/t")
        state["approval_gates"].append({"id": approval_id, "action": "AUTONOMY", "status": "APPROVED", "approver": "owner", "timestamp": "2026-01-01T00:00:00Z"})
        return state

    # gap register
    def test_fixture_register_has_no_critical_finding(self):
        findings = check_gap_register(self.register())
        self.assertEqual(self.codes(findings, "CRITICAL"), set())
        self.assertIn("AREAS_NOT_CHECKED", self.codes(findings, "WARNING"))

    def test_register_must_declare_what_it_examined(self):
        reg = self.register(); del reg["coverage"]
        self.assertIn("NO_COVERAGE_DECLARATION", self.codes(check_gap_register(reg), "CRITICAL"))

    def test_gap_without_evidence_is_rejected(self):
        reg = self.register(); reg["gaps"][0]["evidence"] = []
        self.assertIn("NO_EVIDENCE", self.codes(check_gap_register(reg), "CRITICAL"))

    def test_fixed_gap_needs_fix_evidence_at_the_required_environment(self):
        reg = self.register()
        reg["gaps"][1]["evidence"] = [reg["gaps"][1]["evidence"][0]]  # observation only
        self.assertIn("FIXED_WITHOUT_PROOF", self.codes(check_gap_register(reg), "CRITICAL"))
        reg = self.register(); reg["gaps"][1]["required_environment"] = "LIVE"  # fix proven only at CI
        self.assertIn("FIXED_WITHOUT_PROOF", self.codes(check_gap_register(reg), "CRITICAL"))

    def test_accepted_gap_needs_an_owner_exception_and_ids_must_be_unique(self):
        reg = self.register(); reg["gaps"][2]["exception"] = ""
        self.assertIn("ACCEPTED_WITHOUT_EXCEPTION", self.codes(check_gap_register(reg), "CRITICAL"))
        reg = self.register(); reg["gaps"][1]["id"] = "G-001"
        self.assertIn("DUPLICATE_GAP_ID", self.codes(check_gap_register(reg), "CRITICAL"))

    def test_severe_gap_on_unverified_evidence_only_is_flagged_and_secrets_are_refused(self):
        reg = self.register(); reg["gaps"][0]["evidence"][0]["environment"] = "UNVERIFIED"
        self.assertIn("UNOBSERVED_SEVERE_GAP", self.codes(check_gap_register(reg), "WARNING"))
        reg = self.register(); reg["gaps"][0]["title"] = "api_" + "key = " + "x" * 24  # built at run time so no scanner sees a literal
        self.assertIn("SECRET_IN_REGISTER", self.codes(check_gap_register(reg), "CRITICAL"))

    def test_register_command_exit_code_follows_findings(self):
        with tempfile.TemporaryDirectory() as directory:
            good, bad, out = Path(directory) / "good.json", Path(directory) / "bad.json", Path(directory) / "out.json"
            good.write_text(json.dumps(self.register()))
            broken = self.register(); broken["gaps"][0]["severity"] = "URGENT"; bad.write_text(json.dumps(broken))
            self.assertEqual(main(["check-gap-register", "--register", str(good), "--output", str(out)]), 0)
            self.assertEqual(main(["check-gap-register", "--register", str(bad), "--output", str(out)]), 1)
            self.assertIn("BAD_SEVERITY", out.read_text())

    # run charter
    def test_fixture_charter_is_safe_and_matches_the_recorded_approval(self):
        self.assertEqual(self.codes(validate_run_charter(self.charter()), "CRITICAL"), set())
        self.assertEqual(self.codes(validate_run_charter(self.charter(), self.approved_state()), "CRITICAL"), set())

    def test_charter_never_allows_gated_actions_and_only_allowlisted_ones(self):
        for gated in ("merge", "deploy", "MIGRATION", "send_email"):
            ch = self.charter(); ch["allowed_actions"].append(gated)
            self.assertIn("GATED_ACTION_IN_CHARTER", self.codes(validate_run_charter(ch), "CRITICAL"), gated)
        ch = self.charter(); ch["allowed_actions"].append("run_any_shell_command")
        self.assertIn("ACTION_NOT_ALLOWLISTED", self.codes(validate_run_charter(ch), "CRITICAL"))

    def test_charter_needs_window_budget_stops_checkpoints_and_kill_switch(self):
        ch = self.charter(); ch["window"]["max_wall_clock_minutes"] = 5000
        self.assertIn("BAD_WINDOW", self.codes(validate_run_charter(ch), "CRITICAL"))
        ch = self.charter(); del ch["budget"]
        self.assertIn("BAD_BUDGET", self.codes(validate_run_charter(ch), "CRITICAL"))
        ch = self.charter(); ch["stop_conditions"] = ["one", "two"]
        self.assertIn("TOO_FEW_STOP_CONDITIONS", self.codes(validate_run_charter(ch), "CRITICAL"))
        ch = self.charter(); del ch["checkpoints"]
        self.assertIn("NO_CHECKPOINTS", self.codes(validate_run_charter(ch), "CRITICAL"))
        ch = self.charter(); ch["kill_switch"] = ""
        self.assertIn("MISSING_FIELD", self.codes(validate_run_charter(ch), "CRITICAL"))

    def test_charter_is_refused_without_the_owners_autonomy_approval(self):
        bare = default_state("WO-t", "T", "Objective.", "IMPLEMENTATION", "/tmp/t")
        self.assertIn("AUTONOMY_NOT_APPROVED", self.codes(validate_run_charter(self.charter(), bare), "CRITICAL"))
        wrong = self.approved_state("grill-some-other-order")
        self.assertIn("AUTONOMY_APPROVAL_MISMATCH", self.codes(validate_run_charter(self.charter(), wrong), "CRITICAL"))

    def test_charter_command_exit_code_follows_findings(self):
        with tempfile.TemporaryDirectory() as directory:
            d = Path(directory); out = d / "out.json"
            (d / "ok.json").write_text(json.dumps(self.charter()))
            bad = self.charter(); bad["allowed_actions"].append("merge"); (d / "bad.json").write_text(json.dumps(bad))
            self.assertEqual(main(["validate-charter", "--charter", str(d / "ok.json"), "--output", str(out)]), 0)
            self.assertEqual(main(["validate-charter", "--charter", str(d / "bad.json"), "--output", str(out)]), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
