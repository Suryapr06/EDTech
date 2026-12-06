"""Specification loader, stage definitions, and validation helpers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

SERVICE_DIR = Path(__file__).resolve().parent.parent
SPEC_PATH = SERVICE_DIR / "config" / "agent_spec.json"

WORKFLOW_STAGES: list[dict[str, Any]] = [
    {
        "id": "planning",
        "order": 1,
        "name": "Stage 1: Curriculum Architecture & Planning",
        "description": "Future-ready curriculum blueprint, lesson plan, teacher guide, practice, assessments, and design recommendations.",
        "agents": ["plannerArchitect"],
        "parallel": False,
    },
    {
        "id": "instructional_sme",
        "order": 2,
        "name": "Stage 2: Instructional & SME Review Panel",
        "description": "Clarity, academic accuracy (SME L1), pedagogy (SME L2), systems coherence (SME L3), and architecture review.",
        "agents": ["contentReviewer", "smeLevel1", "smeLevel2", "smeLevel3", "curriculumArchitect"],
        "parallel": False,
    },
    {
        "id": "asset_reviews",
        "order": 3,
        "name": "Stage 3: Parallel Asset & UX Reviews",
        "description": "Concurrent verification of exported PDFs, educational images, and Figma learning UX.",
        "agents": ["pdfReviewer", "imageReviewer", "figmaReviewer"],
        "parallel": True,
    },
    {
        "id": "experience_qa",
        "order": 4,
        "name": "Stage 4: Learning Journey, Leadership & QA Gates",
        "description": "End-to-end learner journey, strategic curriculum leadership, and production QA checks.",
        "agents": ["learningExperienceReviewer", "curriculumLead", "qaReviewer"],
        "parallel": False,
    },
    {
        "id": "final_approval",
        "order": 5,
        "name": "Stage 5: Final Academic Approval",
        "description": "Academic Approval Authority validates completeness, zero critical blockers, and publication readiness.",
        "agents": ["finalApprover"],
        "parallel": False,
    },
]

STAGE_BY_ID = {stage["id"]: stage for stage in WORKFLOW_STAGES}
STAGE_IDS = [stage["id"] for stage in WORKFLOW_STAGES]

ALLOWED_REVIEW_STATUSES = {"Pass", "Conditional Pass", "Fail"}
ALLOWED_FINAL_DECISIONS = {"Approved", "ApprovedWithConditions", "Rejected"}


def load_spec(spec_path: Path | None = None) -> dict[str, Any]:
    path = spec_path or SPEC_PATH
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def save_workflow_rules(rules: dict[str, Any], spec_path: Path | None = None) -> dict[str, Any]:
    path = spec_path or SPEC_PATH
    spec = load_spec(path)
    current = dict(spec.get("workflowRules", {}))

    bool_keys = {
        "allReviewsMandatory",
        "allowParallelAssetReviews",
        "requireEvidenceForRejection",
        "requireEvidenceForApproval",
    }
    int_bounds = {
        "minimumApprovalConfidence": (0, 100),
        "maxRevisionCycles": (1, 20),
        "futureReadinessTargetYears": (1, 10),
    }

    for key, val in rules.items():
        if key in bool_keys:
            if not isinstance(val, bool):
                raise ValueError(f"Rule '{key}' must be a boolean.")
            current[key] = val
        elif key in int_bounds:
            if not isinstance(val, int) or isinstance(val, bool):
                raise ValueError(f"Rule '{key}' must be an integer.")
            lo, hi = int_bounds[key]
            if not (lo <= val <= hi):
                raise ValueError(f"Rule '{key}' must be between {lo} and {hi}.")
            current[key] = val
        else:
            raise ValueError(f"Unknown workflow rule '{key}'.")

    spec["workflowRules"] = current
    with path.open("w", encoding="utf-8") as fh:
        json.dump(spec, fh, indent=2)
        fh.write("\n")
    return spec


def validate_review_payload(
    agent_id: str,
    payload: dict[str, Any],
    spec: dict[str, Any],
) -> list[str]:
    errors: list[str] = []
    rules = spec.get("workflowRules", {})
    required_questions = spec.get("commonReasoningFramework", {}).get("requiredQuestions", [])

    status = payload.get("status")
    if status not in ALLOWED_REVIEW_STATUSES:
        errors.append(f"Invalid status '{status}'. Must be one of {sorted(ALLOWED_REVIEW_STATUSES)}.")

    confidence = payload.get("confidenceScore")
    if not isinstance(confidence, (int, float)) or isinstance(confidence, bool) or not (0 <= confidence <= 100):
        errors.append("confidenceScore must be a number between 0 and 100.")

    for list_field in ("criticalIssues", "majorIssues", "minorIssues", "evidence", "recommendations"):
        val = payload.get(list_field)
        if not isinstance(val, list):
            errors.append(f"Field '{list_field}' must be a list.")

    if not isinstance(payload.get("nextAction"), str) or not payload.get("nextAction", "").strip():
        errors.append("Field 'nextAction' must be a non-empty string.")

    evidence = payload.get("evidence") or []
    if status == "Pass" and rules.get("requireEvidenceForApproval", True) and len(evidence) == 0:
        errors.append("Workflow rule requireEvidenceForApproval=true: at least one piece of evidence is required for Pass.")
    if status == "Fail" and rules.get("requireEvidenceForRejection", True) and len(evidence) == 0:
        errors.append("Workflow rule requireEvidenceForRejection=true: at least one piece of evidence is required for Fail.")

    if agent_id == "finalApprover":
        decision = payload.get("finalDecision")
        allowed = set(spec["agentTemplates"]["finalApprover"].get("allowedDecisions", list(ALLOWED_FINAL_DECISIONS)))
        if decision not in allowed:
            errors.append(f"finalApprover requires finalDecision in {sorted(allowed)}.")

    reasoning = payload.get("reasoning")
    if not isinstance(reasoning, dict):
        errors.append("Field 'reasoning' must be a dict answering commonReasoningFramework.requiredQuestions.")
    else:
        for q in required_questions:
            ans = reasoning.get(q)
            if not isinstance(ans, str) or not ans.strip():
                errors.append(f"Missing commonReasoningFramework answer for: '{q}'")

    return errors
