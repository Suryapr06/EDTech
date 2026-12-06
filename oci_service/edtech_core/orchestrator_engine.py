"""Master Orchestrator workflow engine enforcing 5 stages, quality gates, parallel asset reviews, and audit logs."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import Any

from edtech_core.db_adapter import SuiteDataStore
from edtech_core.orchestrator_eval import run_ai_agent, run_local_agent
from edtech_core.orchestrator_spec import STAGE_BY_ID, STAGE_IDS, WORKFLOW_STAGES, load_spec, validate_review_payload


class WorkflowGateError(Exception):
    def __init__(self, message: str, status_code: int = 409) -> None:
        super().__init__(message)
        self.status_code = status_code


class MasterOrchestrator:
    def __init__(self, store: SuiteDataStore, spec_path=None) -> None:
        self.store = store
        self.spec_path = spec_path

    def get_spec(self) -> dict[str, Any]:
        return load_spec(self.spec_path)

    def evaluate_stage_gate(
        self, package: dict[str, Any], stage_id: str, reviews_in_cycle: list[dict[str, Any]], spec: dict[str, Any]
    ) -> dict[str, Any]:
        stage = STAGE_BY_ID[stage_id]
        rules = spec["workflowRules"]
        min_conf = int(rules.get("minimumApprovalConfidence", 90))
        all_mandatory = bool(rules.get("allReviewsMandatory", True))

        by_agent = {r["agentId"]: r for r in reviews_in_cycle}
        stage_agents = stage["agents"]
        missing_agents = [a for a in stage_agents if a not in by_agent]

        blockers: list[str] = []
        warnings: list[str] = []

        if all_mandatory and missing_agents:
            blockers.append(f"Missing mandatory review(s): {', '.join(missing_agents)}")

        statuses = {by_agent[a]["status"] for a in stage_agents if a in by_agent}
        if "Pass" in statuses and "Fail" in statuses:
            warnings.append("Reviewer conflict detected: stage has both 'Pass' and 'Fail' determinations.")

        for agent_id in stage_agents:
            rev = by_agent.get(agent_id)
            if not rev:
                continue
            if rev["status"] == "Fail":
                blockers.append(f"{agent_id} returned status 'Fail' ({len(rev['criticalIssues'])} critical issue(s)).")
            elif rev["criticalIssues"]:
                blockers.append(f"{agent_id} reported {len(rev['criticalIssues'])} critical issue(s).")
            if float(rev["confidenceScore"]) < min_conf:
                blockers.append(f"{agent_id} confidenceScore {rev['confidenceScore']} is below minimumApprovalConfidence ({min_conf}).")
            elif rev["status"] == "Conditional Pass":
                blockers.append(f"{agent_id} returned 'Conditional Pass'; remediate major issues before advancing.")

            if rules.get("requireEvidenceForApproval", True) and rev["status"] == "Pass" and not rev["evidence"]:
                blockers.append(f"{agent_id} Pass lacks required evidence.")
            if rules.get("requireEvidenceForRejection", True) and rev["status"] == "Fail" and not rev["evidence"]:
                blockers.append(f"{agent_id} Fail lacks required evidence.")

        passed = len(blockers) == 0 and len(missing_agents) == 0
        return {
            "stageId": stage_id,
            "passed": passed,
            "missingAgents": missing_agents,
            "blockers": blockers,
            "warnings": warnings,
            "completedCount": len(stage_agents) - len(missing_agents),
            "totalCount": len(stage_agents),
        }

    def get_workflow_snapshot(self, package_id: str) -> dict[str, Any]:
        package = self.store.get_package(package_id)
        if not package:
            raise WorkflowGateError(f"Package '{package_id}' not found.", status_code=404)

        spec = self.get_spec()
        cycle = package["revisionCycle"]
        reviews_current = self.store.get_reviews(package_id, revision_cycle=cycle)
        reviews_all = self.store.get_reviews(package_id)
        assignments = self.store.get_assignments(package_id, revision_cycle=cycle)
        escalations = self.store.get_escalations(package_id)
        audit_logs = self.store.get_audit_logs(package_id)

        stage_states = []
        prior_all_passed = True
        for stage in WORKFLOW_STAGES:
            gate = self.evaluate_stage_gate(package, stage["id"], reviews_current, spec)
            can_run = prior_all_passed
            if gate["passed"]:
                state_label = "Passed"
            elif gate["completedCount"] > 0:
                state_label = "Blocked" if gate["blockers"] else "In Progress"
            elif can_run:
                state_label = "Ready"
            else:
                state_label = "Locked"

            stage_states.append({**stage, "state": state_label, "canRun": can_run, "gate": gate})
            if not gate["passed"]:
                prior_all_passed = False

        return {
            "package": package,
            "workflowRules": spec["workflowRules"],
            "stages": stage_states,
            "currentCycleReviews": reviews_current,
            "allReviews": reviews_all,
            "assignments": assignments,
            "escalations": escalations,
            "auditLogs": audit_logs,
        }

    def _assert_stage_reachable(self, package: dict[str, Any], stage_id: str, spec: dict[str, Any]) -> None:
        if stage_id not in STAGE_BY_ID:
            raise WorkflowGateError(f"Unknown workflow stage '{stage_id}'.", status_code=400)
        target_idx = STAGE_IDS.index(stage_id)
        reviews = self.store.get_reviews(package["id"], revision_cycle=package["revisionCycle"])
        for prev_id in STAGE_IDS[:target_idx]:
            gate = self.evaluate_stage_gate(package, prev_id, reviews, spec)
            if not gate["passed"]:
                raise WorkflowGateError(
                    f"Cannot skip or enter '{stage_id}': prior stage '{prev_id}' has unsatisfied quality gates: "
                    + "; ".join(gate["blockers"] or gate["missingAgents"]),
                    status_code=409,
                )

    def _execute_single_agent(
        self,
        package: dict[str, Any],
        stage_id: str,
        agent_id: str,
        spec: dict[str, Any],
        mode: str,
        llm_config: dict[str, Any] | None,
        prior_reviews: list[dict[str, Any]],
    ) -> dict[str, Any]:
        cycle = package["revisionCycle"]
        task_id = self.store.create_assignment(package["id"], cycle, stage_id, agent_id, notes=f"Assigned ({mode} mode)")
        self.store.log_audit(package["id"], cycle, "masterOrchestrator", "TASK_ASSIGNED", stage_id, {"taskId": task_id, "agentId": agent_id, "mode": mode})

        if mode in ("llm", "oci_genai", "genai"):
            payload = run_ai_agent(agent_id, package, spec, mode, llm_config or {}, prior_reviews=prior_reviews)
        else:
            payload = run_local_agent(agent_id, package, spec, prior_reviews=prior_reviews)

        errors = validate_review_payload(agent_id, payload, spec)
        if errors:
            self.store.complete_assignment(task_id, status="Failed", notes="; ".join(errors))
            raise WorkflowGateError(f"Review output validation failed for {agent_id}: {'; '.join(errors)}", 422)

        role = spec["agentTemplates"][agent_id]["role"]
        saved = self.store.save_review(
            package_id=package["id"],
            revision_cycle=cycle,
            stage_id=stage_id,
            agent_id=agent_id,
            agent_role=role,
            mode=mode,
            payload=payload,
        )
        self.store.complete_assignment(task_id, status="Completed", notes=f"{payload['status']} (confidence={payload['confidenceScore']})")
        self.store.log_audit(
            package["id"],
            cycle,
            agent_id,
            "REVIEW_SUBMITTED",
            stage_id,
            {
                "status": payload["status"],
                "confidenceScore": payload["confidenceScore"],
                "criticalCount": len(payload["criticalIssues"]),
                "majorCount": len(payload["majorIssues"]),
                "finalDecision": payload.get("finalDecision"),
            },
        )
        return saved

    def run_stage(
        self,
        package_id: str,
        stage_id: str,
        *,
        mode: str = "local",
        llm_config: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        package = self.store.get_package(package_id)
        if not package:
            raise WorkflowGateError(f"Package '{package_id}' not found.", status_code=404)

        spec = self.get_spec()
        self._assert_stage_reachable(package, stage_id, spec)

        stage = STAGE_BY_ID[stage_id]
        cycle = package["revisionCycle"]
        prior_reviews = self.store.get_reviews(package_id, revision_cycle=cycle)
        run_parallel = bool(stage["parallel"] and spec["workflowRules"].get("allowParallelAssetReviews", True))

        self.store.log_audit(package_id, cycle, "masterOrchestrator", "STAGE_STARTED", stage_id, {"agents": stage["agents"], "parallelExecution": run_parallel, "mode": mode})

        if run_parallel and len(stage["agents"]) > 1:
            with ThreadPoolExecutor(max_workers=len(stage["agents"])) as pool:
                futures = [
                    pool.submit(self._execute_single_agent, package, stage_id, agent_id, spec, mode, llm_config, prior_reviews)
                    for agent_id in stage["agents"]
                ]
                for fut in futures:
                    fut.result()
        else:
            for agent_id in stage["agents"]:
                self._execute_single_agent(package, stage_id, agent_id, spec, mode, llm_config, prior_reviews)
                prior_reviews = self.store.get_reviews(package_id, revision_cycle=cycle)

        all_cycle_reviews = self.store.get_reviews(package_id, revision_cycle=cycle)
        gate = self.evaluate_stage_gate(package, stage_id, all_cycle_reviews, spec)

        if gate["warnings"]:
            for warning in gate["warnings"]:
                self.store.create_escalation(package_id, cycle, stage_id, warning, severity="Medium")
                self.store.log_audit(package_id, cycle, "masterOrchestrator", "CONFLICT_DETECTED", stage_id, {"warning": warning})

        if gate["passed"]:
            stage_idx = STAGE_IDS.index(stage_id)
            if stage_id == "final_approval":
                final_rev = next((r for r in all_cycle_reviews if r["agentId"] == "finalApprover"), None)
                final_dec = final_rev.get("finalDecision") if final_rev else "Approved"
                self.store.update_workflow_state(package_id, current_stage="final_approval", workflow_status=final_dec, final_decision=final_dec)
                self.store.log_audit(package_id, cycle, "masterOrchestrator", "APPROVAL_DECISION", stage_id, {"finalDecision": final_dec})
            else:
                next_stage = STAGE_IDS[stage_idx + 1]
                self.store.update_workflow_state(package_id, current_stage=next_stage, workflow_status=f"In Progress ({STAGE_BY_ID[next_stage]['name']})")
                self.store.log_audit(package_id, cycle, "masterOrchestrator", "STAGE_GATE_PASSED", stage_id, {"advancedTo": next_stage})
        else:
            reason = "; ".join(gate["blockers"])
            self.store.create_escalation(package_id, cycle, stage_id, reason, severity="High")
            final_dec = None
            if stage_id == "final_approval":
                final_rev = next((r for r in all_cycle_reviews if r["agentId"] == "finalApprover"), None)
                final_dec = final_rev.get("finalDecision") if final_rev else "Rejected"
            self.store.update_workflow_state(
                package_id,
                current_stage=stage_id,
                workflow_status="Gate Blocked (Needs Revision)",
                final_decision=final_dec if stage_id == "final_approval" else ...,
            )
            self.store.log_audit(package_id, cycle, "masterOrchestrator", "STAGE_GATE_BLOCKED", stage_id, {"blockers": gate["blockers"]})

        return self.get_workflow_snapshot(package_id)

    def run_pipeline(
        self,
        package_id: str,
        *,
        mode: str = "local",
        llm_config: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        snapshot = self.get_workflow_snapshot(package_id)
        for stage in snapshot["stages"]:
            if not stage["gate"]["passed"]:
                snapshot = self.run_stage(package_id, stage["id"], mode=mode, llm_config=llm_config)
                latest_stage = next(s for s in snapshot["stages"] if s["id"] == stage["id"])
                if not latest_stage["gate"]["passed"]:
                    break
        return snapshot

    def submit_manual_review(
        self, package_id: str, stage_id: str, agent_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        package = self.store.get_package(package_id)
        if not package:
            raise WorkflowGateError(f"Package '{package_id}' not found.", status_code=404)
        spec = self.get_spec()
        if stage_id not in STAGE_BY_ID or agent_id not in STAGE_BY_ID[stage_id]["agents"]:
            raise WorkflowGateError(f"Agent '{agent_id}' does not belong to stage '{stage_id}'.", status_code=400)
        self._assert_stage_reachable(package, stage_id, spec)

        errors = validate_review_payload(agent_id, payload, spec)
        if errors:
            raise WorkflowGateError("Validation failed: " + "; ".join(errors), status_code=422)

        cycle = package["revisionCycle"]
        role = spec["agentTemplates"][agent_id]["role"]
        self.store.save_review(package_id=package_id, revision_cycle=cycle, stage_id=stage_id, agent_id=agent_id, agent_role=role, mode="manual", payload=payload)
        self.store.log_audit(package_id, cycle, agent_id, "MANUAL_REVIEW_SUBMITTED", stage_id, {"status": payload["status"], "confidenceScore": payload["confidenceScore"]})

        reviews = self.store.get_reviews(package_id, revision_cycle=cycle)
        gate = self.evaluate_stage_gate(package, stage_id, reviews, spec)
        if gate["passed"]:
            self.store.resolve_escalations(package_id, cycle, f"Gate satisfied by manual review for {agent_id}.")
            stage_idx = STAGE_IDS.index(stage_id)
            if stage_id == "final_approval":
                dec = payload.get("finalDecision", "Approved")
                self.store.update_workflow_state(package_id, current_stage="final_approval", workflow_status=dec, final_decision=dec)
            else:
                next_stage = STAGE_IDS[stage_idx + 1]
                self.store.update_workflow_state(package_id, current_stage=next_stage, workflow_status=f"In Progress ({STAGE_BY_ID[next_stage]['name']})")
            self.store.log_audit(package_id, cycle, "masterOrchestrator", "STAGE_GATE_PASSED", stage_id, {"via": "manualReview"})
        else:
            self.store.update_workflow_state(package_id, current_stage=stage_id, workflow_status="Gate Blocked (Needs Revision)")

        return self.get_workflow_snapshot(package_id)

    def start_revision_cycle(self, package_id: str, notes: str = "") -> dict[str, Any]:
        package = self.store.get_package(package_id)
        if not package:
            raise WorkflowGateError(f"Package '{package_id}' not found.", status_code=404)

        spec = self.get_spec()
        max_cycles = int(spec["workflowRules"].get("maxRevisionCycles", 5))
        current_cycle = package["revisionCycle"]

        if current_cycle >= max_cycles:
            self.store.create_escalation(
                package_id,
                current_cycle,
                package["currentStage"],
                f"Maximum revision cycles ({max_cycles}) reached. Executive curriculum lead intervention required.",
                severity="Critical",
            )
            self.store.update_workflow_state(package_id, workflow_status=f"Escalated (Max {max_cycles} Revisions Reached)")
            self.store.log_audit(package_id, current_cycle, "masterOrchestrator", "MAX_REVISIONS_EXCEEDED", package["currentStage"], {"maxRevisionCycles": max_cycles})
            raise WorkflowGateError(f"Cannot start new revision: maxRevisionCycles ({max_cycles}) reached.", status_code=409)

        new_cycle = current_cycle + 1
        self.store.resolve_escalations(package_id, current_cycle, f"Superseded by Revision Cycle {new_cycle}.")
        self.store.update_workflow_state(
            package_id,
            current_stage="planning",
            workflow_status=f"Revision Cycle {new_cycle} Ready",
            revision_cycle=new_cycle,
            final_decision=None,
        )
        self.store.log_audit(
            package_id,
            new_cycle,
            "masterOrchestrator",
            "REVISION_CYCLE_STARTED",
            "planning",
            {"previousCycle": current_cycle, "notes": notes or "Author revision initiated"},
        )
        return self.get_workflow_snapshot(package_id)
