"""14-Agent Evaluation Engine (Deterministic Built-in + OCI GenAI + OpenAI/Gemini Compatible)."""

from __future__ import annotations

import json
import re
from typing import Any

from edtech_core.oci_genai import extract_json_object, invoke_chat_completion, resolve_ai_mode
from edtech_core.orchestrator_spec import validate_review_payload


def _has_any(text: str, keywords: list[str]) -> bool:
    lowered = text.lower()
    return any(kw in lowered for kw in keywords)


def _snippet(text: str, limit: int = 110) -> str:
    cleaned = " ".join(text.split())
    if not cleaned:
        return "(empty)"
    return cleaned if len(cleaned) <= limit else cleaned[: limit - 3] + "..."


def _count_words(text: str) -> int:
    return len(re.findall(r"\b\w+\b", text))


def _build_reasoning(
    agent_id: str,
    role: str,
    focus_list: list[str],
    package: dict[str, Any],
    evidence: list[str],
    critical: list[str],
    major: list[str],
    minor: list[str],
    status: str,
    target_years: int,
) -> dict[str, str]:
    title = package.get("title", "Untitled Package")
    grade = package.get("gradeLevel", "Unspecified Grade")
    subject = package.get("subject", "Unspecified Subject")
    focus_str = ", ".join(focus_list) if focus_list else role

    supporting = "; ".join(evidence[:2]) if evidence else f"Reviewed package '{title}' sections."
    contradicting = (
        "; ".join((critical + major)[:2])
        if (critical or major)
        else "No critical or major contradictions detected in the inspected artifacts."
    )
    assumptions = f"Assumes {grade} learners have baseline literacy for {subject} and teachers follow the provided guide."
    alternatives = (
        "An alternative reviewer could weigh direct instruction efficiency higher than inquiry-based pacing."
        if status == "Pass"
        else "An alternative reviewer might treat missing scaffolds as teacher-supplied at runtime, though this risks inconsistency."
    )
    student_risk = (
        "; ".join(critical[:1] or major[:1])
        if (critical or major)
        else "Low risk: learners receive structured scaffolding, clear examples, and accessible checks."
    )
    teacher_risk = (
        "Teachers may lack answer keys, timing cues, or misconception alerts during live instruction."
        if (critical or major)
        else "Low risk: pacing and differentiation notes support consistent classroom delivery."
    )
    scale_risk = (
        "High variance across classrooms if missing templates/rubrics are left implicit."
        if (critical or major)
        else "Low scalability risk: modular structure and standards tags transfer across cohorts."
    )
    future_risk = (
        f"Content lacks durable transfer or AI/modern literacy cues for a {target_years}-year horizon."
        if any("future" in i.lower() or "transfer" in i.lower() or "ai" in i.lower() for i in (critical + major + minor))
        else f"Aligned with a {target_years}-year curriculum horizon emphasizing transferable reasoning."
    )
    disagreement = (
        "Yes — pedagogical weighting (e.g., inquiry vs. explicit drill) may vary, though missing artifacts are objective."
        if (critical or major or minor)
        else "Possible on minor stylistic preferences, but standards and quality evidence strongly support Pass."
    )
    defensible = (
        f"Yes. Decision '{status}' is backed by {len(evidence)} cited evidence item(s) and {len(critical)} critical / {len(major)} major finding(s)."
    )

    return {
        "What am I evaluating?": f"Evaluating '{title}' ({grade}, {subject}) as {role} focusing on: {focus_str}.",
        "Why is it important?": f"Ensuring {focus_str} prevents learning gaps, instructional ambiguity, and downstream rework.",
        "What evidence supports it?": supporting,
        "What evidence contradicts it?": contradicting,
        "What assumptions exist?": assumptions,
        "What alternative interpretation exists?": alternatives,
        "What student risks exist?": student_risk,
        "What teacher risks exist?": teacher_risk,
        "What scalability risks exist?": scale_risk,
        "What future-readiness risks exist?": future_risk,
        "Can another expert disagree?": disagreement,
        "Can I defend my recommendation with evidence?": defensible,
    }


def _finalize_review(
    agent_id: str,
    agent_spec: dict[str, Any],
    package: dict[str, Any],
    spec: dict[str, Any],
    *,
    score: int,
    critical: list[str],
    major: list[str],
    minor: list[str],
    evidence: list[str],
    recommendations: list[str],
    prior_reviews: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    rules = spec.get("workflowRules", {})
    min_conf = int(rules.get("minimumApprovalConfidence", 90))
    target_years = int(rules.get("futureReadinessTargetYears", 3))
    score = max(0, min(100, int(score)))

    if critical or score < 70:
        status = "Fail"
    elif major or score < min_conf:
        status = "Conditional Pass"
    else:
        status = "Pass"

    if not evidence:
        evidence.append(
            f"Inspected package '{package.get('title')}' (Lesson Plan: {_count_words(package['content'].get('lessonPlan', ''))} words)."
        )

    if status == "Pass":
        next_action = "Advance to next workflow gate."
    elif status == "Conditional Pass":
        next_action = f"Address {len(major)} major / {len(minor)} minor item(s) to raise confidence >= {min_conf}%."
    else:
        next_action = f"Block advancement and trigger revision cycle to resolve {len(critical)} critical issue(s)."

    focus_list = (
        agent_spec.get("focusAreas")
        or agent_spec.get("mustEvaluate")
        or agent_spec.get("allowedDecisions")
        or [agent_spec.get("role", agent_id)]
    )
    reasoning = _build_reasoning(
        agent_id,
        agent_spec.get("role", agent_id),
        focus_list,
        package,
        evidence,
        critical,
        major,
        minor,
        status,
        target_years,
    )

    payload: dict[str, Any] = {
        "status": status,
        "confidenceScore": score,
        "criticalIssues": critical,
        "majorIssues": major,
        "minorIssues": minor,
        "evidence": evidence,
        "recommendations": recommendations or ["Maintain current quality standards and continue monitoring."],
        "nextAction": next_action,
        "reasoning": reasoning,
    }

    if agent_id == "finalApprover":
        prior = prior_reviews or []
        all_other_agents = [k for k in spec.get("agentTemplates", {}) if k not in {"masterOrchestrator", "finalApprover"}]
        completed_ids = {r["agentId"] for r in prior}
        missing = [a for a in all_other_agents if a not in completed_ids]
        any_fail = any(r["status"] == "Fail" for r in prior)
        any_low_conf = any(float(r["confidenceScore"]) < min_conf for r in prior)

        if critical or missing or any_fail:
            decision = "Rejected"
            payload["status"] = "Fail"
        elif major or any_low_conf or score < min_conf:
            decision = "ApprovedWithConditions"
            payload["status"] = "Conditional Pass"
        else:
            decision = "Approved"
            payload["status"] = "Pass"
        payload["finalDecision"] = decision
        payload["nextAction"] = (
            "Publish curriculum package to production catalog & OCI Object Storage master."
            if decision == "Approved"
            else ("Release conditionally pending tracked remediations." if decision == "ApprovedWithConditions" else "Return package for revision cycle.")
        )

    return payload


def run_local_agent(
    agent_id: str,
    package: dict[str, Any],
    spec: dict[str, Any],
    prior_reviews: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    agent_spec = spec["agentTemplates"][agent_id]
    content = package.get("content", {})
    assets = package.get("assets", {})
    standards = package.get("standards", [])

    lesson = content.get("lessonPlan", "")
    guide = content.get("teacherGuide", "")
    practice = content.get("practiceItems", "")
    assessment = content.get("assessment", "")
    answer_key = content.get("answerKey", "")
    design_rec = content.get("designRecommendations", "")
    all_text = "\n".join([lesson, guide, practice, assessment, answer_key, design_rec])

    pdf_asset = assets.get("pdf", "")
    img_asset = assets.get("images", "")
    figma_asset = assets.get("figma", "")

    critical: list[str] = []
    major: list[str] = []
    minor: list[str] = []
    evidence: list[str] = []
    recs: list[str] = []
    score = 96

    if agent_id == "plannerArchitect":
        evidence.append(f"Lesson plan excerpt ({_count_words(lesson)} words): '{_snippet(lesson)}'")
        evidence.append(f"Standards tagged: {len(standards)} item(s).")
        if _count_words(lesson) < 35:
            critical.append("Lesson plan lacks structured pacing, learning objectives, and engaging activity flow.")
            score -= 28
        if not _has_any(all_text, ["ai", "transfer", "critical thinking", "inquiry", "audit", "future"]):
            major.append("Missing explicit future-ready / critical-thinking / AI-assisted learning integration for a 2-3 year horizon.")
            score -= 12
            recs.append("Add a transferable real-world prompt or AI-assisted inquiry checkpoint.")
        if not answer_key.strip():
            critical.append("Missing plannerArchitect required output: 'answerKey'.")
            score -= 20
        if not design_rec.strip():
            major.append("Missing plannerArchitect required output: 'designRecommendations'.")
            score -= 10
            recs.append("Document visual hierarchy, accessibility, and cognitive load design recommendations.")
        if not standards:
            major.append("No curriculum standards linked to package.")
            score -= 10

    elif agent_id == "contentReviewer":
        evidence.append(f"Instructional text word count: {_count_words(lesson + ' ' + guide)}; Practice: '{_snippet(practice)}'")
        if _count_words(lesson) < 30:
            critical.append("Lesson instructions are overly terse and ambiguous for independent learner comprehension.")
            score -= 25
        if not _has_any(lesson + guide, ["objective", "hook", "closure", "step", "duration", "minutes", "pacing"]):
            major.append("Content flow lacks clear lesson staging (hook, guided inquiry, closure).")
            score -= 12
            recs.append("Structure lesson sections with explicit timeboxes and transition cues.")
        if _has_any(all_text, ["maybe", "etc.", "stuff"]):
            minor.append("Informal phrasing ('maybe'/'etc.') detected; tighten instructional language.")
            score -= 4
        if not _has_any(all_text, ["accessibility", "dyslexia", "sentence frames", "alt-text", "alt text", "oral"]):
            major.append("Readability and learner comprehension supports (e.g., sentence frames, accessibility options) are unspecified.")
            score -= 8

    elif agent_id == "smeLevel1":
        evidence.append(f"Standards: {', '.join(standards) if standards else 'None'}; Answer Key: '{_snippet(answer_key)}'")
        if not standards:
            critical.append("Standards alignment cannot be verified because zero standards are specified.")
            score -= 24
        if not answer_key.strip():
            critical.append("Answer key is empty; solution validation and calculation verification failed.")
            score -= 30
            recs.append("Provide worked solutions and scoring criteria for every practice and assessment item.")
        elif _count_words(answer_key) < 15:
            major.append("Answer key is too brief to verify reasoning steps and terminology accuracy.")
            score -= 10
        if not _has_any(all_text, ["calculate", "percentage", "rubric", "definition", "bias", "fraction", "denominator", "criteria"]):
            minor.append("Subject-specific academic terminology could be defined more explicitly.")
            score -= 5

    elif agent_id == "smeLevel2":
        evidence.append(f"Teacher guide excerpt: '{_snippet(guide)}'")
        if not _has_any(all_text, ["differentiation", "scaffold", "extension", "intervention", "misconception"]):
            critical.append("Missing pedagogical scaffolding, differentiation, misconception alerts, and intervention support.")
            score -= 28
            recs.append("Add differentiation tiers, worked-example scaffolds, and common misconception remediation.")
        else:
            if not _has_any(all_text, ["intervention", "scaffold"]):
                major.append("Intervention scaffolds for struggling learners are under-specified.")
                score -= 10
            if not _has_any(all_text, ["extension", "enrichment", "challenge"]):
                minor.append("Enrichment opportunity for advanced learners can be expanded.")
                score -= 4
        if _has_any(guide, ["memorize the rule", "silently", "20 worksheet"]):
            major.append("Rote procedural focus ('memorize the rule' / silent drills) undermines conceptual mastery.")
            score -= 14
            recs.append("Replace rote drill instructions with conceptual visual modeling and discourse.")

    elif agent_id == "smeLevel3":
        evidence.append(f"Target horizon: {package.get('targetHorizonYears', 3)} years; Assessment: '{_snippet(assessment)}'")
        if not _has_any(all_text, ["transfer", "exit ticket", "rubric", "formative", "progression", "subgroup"]):
            major.append("Unit coherence and skill-transfer mechanisms across lessons are not clearly articulated.")
            score -= 15
            recs.append("Include a transfer task and vertical/horizontal progression bridge to adjacent units.")
        if _count_words(assessment) < 15:
            major.append("Assessment design lacks validity evidence (rubrics or multi-level cognitive checks).")
            score -= 12

    elif agent_id == "curriculumArchitect":
        evidence.append(f"Scope covers {len(standards)} standard(s) at {package.get('gradeLevel')}; Design: '{_snippet(design_rec)}'")
        if len(standards) < 1:
            critical.append("No standards coverage mapping present.")
            score -= 25
        elif len(standards) == 1 and _count_words(lesson) < 40:
            major.append("Single-standard scope lacks dependency mapping and multi-lesson skill pathway.")
            score -= 12
            recs.append("Document prerequisite skills and follow-on pathway dependencies.")
        if not design_rec.strip():
            major.append("Scalability and architecture design notes are missing.")
            score -= 10

    elif agent_id == "pdfReviewer":
        evidence.append(f"PDF Asset Spec: '{_snippet(pdf_asset)}'")
        if not pdf_asset.strip():
            critical.append("No PDF export metadata or layout specification provided for print-readiness review.")
            score -= 30
        else:
            if _has_any(pdf_asset, ["8pt", "insufficient answer space", "no tags", "dense"]):
                critical.append("PDF fails print & accessibility check (8pt typography, insufficient answer space, untagged structure).")
                score -= 32
                recs.append("Increase body font to >=11pt, add boxed answer space, and export tagged PDF/UA headings.")
            if not _has_any(pdf_asset, ["margin", "dpi", "pt", "tagged", "screen reader", "answer space", "contrast"]):
                major.append("PDF lacks explicit accessibility tagging and answer-space verification.")
                score -= 12

    elif agent_id == "imageReviewer":
        evidence.append(f"Image Asset Spec: '{_snippet(img_asset)}'")
        if not img_asset.strip():
            critical.append("No educational image descriptions or visual assets supplied.")
            score -= 28
        else:
            if _has_any(img_asset, ["blurry", "without labels", "no alt", "without alt"]):
                critical.append("Image asset lacks visual clarity, instructional labeling, and alt-text accessibility.")
                score -= 30
                recs.append("Replace low-resolution images with high-contrast labeled diagrams and descriptive alt-text.")
            if not _has_any(img_asset, ["diverse", "inclusiv", "alt-text", "alt text", "label", "high-contrast"]):
                major.append("Image inclusivity or alt-text labeling needs explicit verification.")
                score -= 10

    elif agent_id == "figmaReviewer":
        evidence.append(f"Figma UX Spec: '{_snippet(figma_asset)}'")
        if not figma_asset.strip():
            critical.append("Missing Figma UX specification; student journey and visual hierarchy cannot be verified.")
            score -= 28
            recs.append("Attach Figma frame link/notes specifying typography hierarchy, keyboard tab order, and WCAG contrast.")
        else:
            if not _has_any(figma_asset, ["hierarchy", "wcag", "contrast", "tab order", "responsive", "grid"]):
                major.append("Figma UX notes omit WCAG contrast tokens or keyboard navigation hierarchy.")
                score -= 12

    elif agent_id == "learningExperienceReviewer":
        evidence.append(f"Learner Journey: Hook/Activity '{_snippet(lesson)}' -> Assessment '{_snippet(assessment)}'")
        if _count_words(lesson) < 35 or _has_any(lesson, ["20 worksheet", "silently"]):
            critical.append("Learner journey lacks motivational hook, active transitions, and engaging interaction.")
            score -= 26
            recs.append("Redesign opening hook and collaborative transitions to sustain student motivation.")
        if not _has_any(all_text, ["collaborative", "peer", "think-pair-share", "group", "hook"]):
            major.append("Minimal peer collaboration or interactive reflection points across the learning flow.")
            score -= 10

    elif agent_id == "curriculumLead":
        evidence.append(f"Strategic fit for {package.get('gradeLevel')} ({package.get('subject')}), {package.get('targetHorizonYears', 3)}y horizon.")
        if not _has_any(all_text, ["rubric", "teacher", "assessment"]) or _count_words(all_text) < 60:
            major.append("Implementation feasibility and strategic instructional quality are below publication bar.")
            score -= 18
            recs.append("Expand teacher implementation notes and align strategic outcome metrics.")
        if not standards:
            major.append("Missing standards alignment for strategic approval.")
            score -= 12

    elif agent_id == "qaReviewer":
        empty_fields = [k for k in ("lessonPlan", "teacherGuide", "practiceItems", "assessment", "answerKey", "designRecommendations") if not str(content.get(k, "")).strip()]
        evidence.append(f"QA completeness check across 6 content fields and 3 asset specs; empty content fields={len(empty_fields)}.")
        if empty_fields:
            critical.append(f"Production readiness failure: empty required content field(s): {', '.join(empty_fields)}.")
            score -= min(35, 14 * len(empty_fields))
            recs.append(f"Populate missing content fields before publication: {', '.join(empty_fields)}.")
        empty_assets = [k for k, v in assets.items() if not str(v).strip()]
        if empty_assets:
            major.append(f"Incomplete asset metadata for: {', '.join(empty_assets)}.")
            score -= 8 * len(empty_assets)
        if not practice.strip() or not re.search(r"(^|\n)\s*\d+[\.\)]", practice):
            minor.append("Practice item numbering should use consistent '1.' formatting.")
            score -= 3

    elif agent_id == "finalApprover":
        prior = prior_reviews or []
        failing = [r["agentId"] for r in prior if r["status"] == "Fail"]
        conditional = [r["agentId"] for r in prior if r["status"] == "Conditional Pass"]
        evidence.append(
            f"Aggregated {len(prior)} prior review(s): {len(prior) - len(failing) - len(conditional)} Pass, {len(conditional)} Conditional, {len(failing)} Fail."
        )
        if failing:
            critical.append(f"Blocking Fail status from required reviewer(s): {', '.join(failing)}.")
            score = min(score, 62)
            recs.append(f"Resolve blocking findings from: {', '.join(failing)}.")
        elif conditional:
            major.append(f"Conditional Pass items remain from: {', '.join(conditional)}.")
            score = min(score, 86)
            recs.append(f"Clear conditional recommendations from: {', '.join(conditional)} to achieve >= 90% confidence.")
        else:
            avg_conf = sum(float(r["confidenceScore"]) for r in prior) / len(prior) if prior else 95
            score = round(avg_conf)

    return _finalize_review(
        agent_id,
        agent_spec,
        package,
        spec,
        score=score,
        critical=critical,
        major=major,
        minor=minor,
        evidence=evidence,
        recommendations=recs,
        prior_reviews=prior_reviews,
    )


def run_ai_agent(
    agent_id: str,
    package: dict[str, Any],
    spec: dict[str, Any],
    mode: str,
    llm_config: dict[str, Any],
    prior_reviews: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Execute an agent via OCI GenAI or OpenAI/Gemini endpoint, enforcing exact agent_spec JSON schema."""
    effective_mode = resolve_ai_mode(mode, llm_config)
    if effective_mode == "local":
        return run_local_agent(agent_id, package, spec, prior_reviews=prior_reviews)

    agent_spec = spec["agentTemplates"][agent_id]
    questions = spec["commonReasoningFramework"]["requiredQuestions"]
    response_fmt = spec["reviewResponseFormat"]
    rules = spec["workflowRules"]
    extra_final = (
        '\nAlso include "finalDecision": "Approved" | "ApprovedWithConditions" | "Rejected".'
        if agent_id == "finalApprover"
        else ""
    )

    system_msg = (
        f"Role: {agent_spec['role']}\n"
        f"{agent_spec['systemPrompt']}\n\n"
        f"Workflow Rules: {json.dumps(rules)}\n"
        f"You MUST return ONLY a valid JSON object matching this exact schema:\n"
        f"{json.dumps(response_fmt, indent=2)}\n"
        f'Plus a "reasoning" object mapping EVERY one of these required questions to a concise evidence-backed answer:\n'
        f"{json.dumps(questions, indent=2)}{extra_final}"
    )

    user_msg = json.dumps(
        {
            "agentId": agent_id,
            "focusAreas": agent_spec.get("focusAreas") or agent_spec.get("mustEvaluate") or [],
            "curriculumPackage": package,
            "priorReviewsSummary": [
                {
                    "agentId": r["agentId"],
                    "status": r["status"],
                    "confidenceScore": r["confidenceScore"],
                    "criticalIssues": r["criticalIssues"],
                    "majorIssues": r["majorIssues"],
                }
                for r in (prior_reviews or [])
            ],
        },
        indent=2,
    )

    raw_text = invoke_chat_completion(system_msg, user_msg, mode=effective_mode, llm_config=llm_config, temperature=0.2)
    parsed = extract_json_object(raw_text)
    errors = validate_review_payload(agent_id, parsed, spec)
    if errors:
        raise ValueError(f"AI output for {agent_id} failed spec validation: {'; '.join(errors)}")
    return parsed
