"""Tool 3: Justified Mathematics Planner Creator (Local + OCI GenAI + OpenAI/Gemini Compatible)."""

from __future__ import annotations

import json
import re
from typing import Any

from edtech_core.oci_genai import extract_json_object, invoke_chat_completion, resolve_ai_mode
from edtech_core.planner_knowledge import (
    AGE_GROUP_PROFILES,
    COUNTRY_PROFILES,
    CROSS_COUNTRY_INNOVATIONS,
    UNCONVENTIONAL_REVIEWER_GEMS,
)
from edtech_core.planner_research import run_web_research


def _compute_session_blocks(session_minutes: int) -> list[dict[str, Any]]:
    total = max(20, min(180, int(session_minutes)))
    hook = max(4, round(total * 0.15))
    productive_fail = max(5, round(total * 0.17))
    neriage_concept = max(6, round(total * 0.25))
    practical_lab = max(5, round(total * 0.23))
    ai_audit_game = max(3, round(total * 0.10))
    closure = total - (hook + productive_fail + neriage_concept + practical_lab + ai_audit_game)
    if closure < 3:
        neriage_concept -= 3 - closure
        closure = 3
    return [
        {"phase": "1. Curiosity Hook & Story Mystery", "minutes": hook},
        {"phase": "2. Productive Failure Warm-Challenge (Pre-Formula)", "minutes": productive_fail},
        {"phase": "3. Practical CPA + Cross-Country Strategy Synthesis", "minutes": neriage_concept},
        {"phase": "4. Hands-On Game / Real-World Builder Lab", "minutes": practical_lab},
        {"phase": "5. 'Spot-the-Bot-Mistake' Verification & Sanity Bet", "minutes": ai_audit_game},
        {"phase": "6. Exit Ticket & Home Connection", "minutes": closure},
    ]


def _restriction_adaptations(restrictions: str, tools: str, class_format: str) -> list[str]:
    lower = f"{restrictions} {tools} {class_format}".lower()
    adaptations = []
    if re.search(r"\b(no|without|zero)\b.{0,20}\b(screen|screens|device|devices|laptop|laptops|tech)\b", lower) or any(
        k in lower for k in ["offline", "zero-tech", "printable", "screen-free"]
    ):
        adaptations.append(
            "Zero-Screen Compliance: All 'Spot-the-Bot-Mistake' and interactive games run via printed 'Bot Card' slips and physical tokens—no student devices required."
        )
    if re.search(r"\b(no|without)\b.{0,15}\bcalculator", lower) or "mental math" in lower:
        adaptations.append(
            "No-Calculator Compliance: Computation focuses on friendly numbers, estimation bounds, and mental partitioning."
        )
    if any(k in lower for k in ["bilingual", "ell", "esl", "english learner"]):
        adaptations.append(
            "Language Scaffold: Visual bar/area diagrams precede word-heavy prompts, paired with bilingual sentence frames."
        )
    if any(k in lower for k in ["dyscalculia", "neurodivergent", "adhd", "dyslexia", "special"]):
        adaptations.append(
            "Neuro-Inclusive Design: Chunked 10–14 min bursts, color-coded step anchors, and oral/tactile response parity."
        )
    if restrictions.strip():
        adaptations.append(f"User Context Applied ({class_format}): Configured for '{tools}' honoring: '{restrictions.strip()}'.")
    elif not adaptations:
        adaptations.append(f"Context-Aligned Delivery ({class_format}): Tailored pacing and materials for '{tools}'.")
    return adaptations


def generate_justified_math_planner(
    user_input: dict[str, Any],
    *,
    mode: str = "local",
    llm_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    context_topic = str(user_input.get("context") or "Proportional Reasoning & Real-World Ratios").strip()
    age_key = str(user_input.get("ageGroup") or "10-11").strip()
    if age_key not in AGE_GROUP_PROFILES:
        age_key = "10-11"
    country = str(user_input.get("targetCountry") or "United States").strip()
    if country not in COUNTRY_PROFILES:
        country = "United States"
    session_minutes = int(user_input.get("sessionLengthMinutes") or 60)
    restrictions = str(user_input.get("additionalContext") or "").strip()

    prior_level = str(user_input.get("priorKnowledge") or "Mixed-Ability").strip()
    class_format = str(user_input.get("deliveryFormat") or "Whole Classroom (20–30 students)").strip()
    tools = str(user_input.get("availableTools") or "Paper, manipulatives, optional projector").strip()
    assessment_priority = str(user_input.get("assessmentPriority") or "Conceptual Mastery + Transfer").strip()
    horizon_years = int(user_input.get("futureHorizonYears") or 2)
    enable_web = bool(user_input.get("enableWebResearch", True))

    c_profile = COUNTRY_PROFILES[country]
    age_profile = AGE_GROUP_PROFILES[age_key]
    standard_code = c_profile["standardCodesByAge"][age_key]
    butter = CROSS_COUNTRY_INNOVATIONS[c_profile["butterBorrowKey"]]
    blocks = _compute_session_blocks(session_minutes)
    adaptations = _restriction_adaptations(restrictions, tools, class_format)
    research = run_web_research(context_topic, country, age_profile["label"], enable_live_web=enable_web)

    effective_mode = resolve_ai_mode(mode, llm_config)
    if effective_mode != "local":
        return _generate_with_ai(
            user_input=user_input,
            country=country,
            c_profile=c_profile,
            age_profile=age_profile,
            standard_code=standard_code,
            butter=butter,
            blocks=blocks,
            research=research,
            effective_mode=effective_mode,
            llm_config=llm_config or {},
        )

    gems = UNCONVENTIONAL_REVIEWER_GEMS[:3]
    research_bullets = "\n".join(
        f"- **{r['source']} — {r['title']}:** {r['insight']}" + (f" ({r['url']})" if r["url"] else "")
        for r in research["findings"]
    )
    pacing_lines = "\n".join(f"- **{b['phase']} ({b['minutes']} min)**" for b in blocks)
    adaptation_lines = "\n".join(f"- {a}" for a in adaptations)

    lesson_plan = (
        f"# Mathematics Lesson Planner: {context_topic}\n"
        f"- **Target Country & Standard:** {country} — {c_profile['framework']}\n"
        f"- **Mapped Standard Code:** {standard_code}\n"
        f"- **Age Group:** {age_profile['label']} | **Session Length:** {session_minutes} minutes\n"
        f"- **Prior Knowledge:** {prior_level} | **Delivery:** {class_format} | **Tools:** {tools}\n"
        f"- **Future-Proof Horizon:** Next {horizon_years} year(s) (AI-era estimation, modeling & verification)\n"
        f"- **Enjoyment & Practical Theme:** {age_profile['enjoymentTheme']}\n\n"
        f"## Restriction & Supporting Context Compliance\n{adaptation_lines}\n\n"
        f"## Timeboxed Instructional Flow ({session_minutes} min total)\n{pacing_lines}\n\n"
        f"### Practical Kid-Friendly Hook & Concept Explanation\n"
        f"Instead of opening with abstract rules for **{context_topic}**, launch with a tactile '{age_profile['enjoymentTheme']}' scenario. "
        f"Move systematically through **Concrete (physical/visual strips) → Pictorial (diagram) → Abstract (symbols)**.\n\n"
        f"> **Justification:** {age_profile['cognitiveGuard']} Chunking into {age_profile['chunkMinutes']}-minute bursts sustains attention and directly aligns with {standard_code}.\n\n"
        f"## 'Butter on Top' Cross-Country Innovation (Not Native to {country})\n"
        f"- **Borrowed Concept:** {butter['title']} (from **{butter['originCountries']}**)\n"
        f"- **Why Missing Locally:** {butter['whyMissingLocally']}\n"
        f"- **Why It Boosts Team Credibility:** {butter['credibilityImpact']}\n\n"
        f"## Unconventional 'Reviewer-Wow' Strategies\n"
        + "\n".join(f"- **{g['name']}:** {g['description']}\n  - *Justification:* {g['justification']}" for g in gems)
        + f"\n\n## Deep Web Research Grounding (Live Hits: {research['liveHitsCount']})\n{research_bullets}"
    )

    teacher_guide = (
        f"# Teacher Guide & Script: {context_topic} ({country})\n\n"
        f"## Facilitation Script & Productive Failure Protocol\n"
        f"During Phase 2 ({blocks[1]['minutes']} min), collect 3 distinct student attempts (visual, intuitive, flawed shortcut) for Japanese-style synthesis.\n\n"
        f"## Differentiation & Scaffolding Tiers ({prior_level})\n"
        f"- **Intervention Support:** Sentence frames, pre-partitioned visual strips, and backward-faded worked examples.\n"
        f"- **Core Mastery:** Estimation 'Confidence Bet' before computing exact values.\n"
        f"- **Extension / Olympiad Stretch:** Invariant challenge ('What stays constant if every input doubles?').\n\n"
        f"## Misconception Alert & Repair Matrix\n"
        f"1. **Mechanical Rule Without Meaning:** Force a visual diagram check before symbols.\n"
        f"2. **Blind Trust in Automated Output:** Run the 'Spot-the-Bot-Mistake' verification card."
    )

    practice_items = (
        f"# Practical & Engaging Practice Set: {context_topic}\n\n"
        f"1. **Hands-On Practical Builder ({age_profile['enjoymentTheme']}):** Model a real-life scenario for {context_topic} using visual bars; lock in your low–high estimation bound first.\n"
        f"2. **Goal-Free Discovery Task:** Inspect the scenario data card and list 3 true mathematical relationships before answering.\n"
        f"3. **'Spot-the-AI-Bot-Mistake' Audit:** Critique a flawed AI shortcut for {context_topic} and write a 2-sentence fix.\n"
        f"4. **Cross-Country Stretch (Invariant Puzzle):** Change one quantity and prove which relationship stays invariant."
    )

    assessment = (
        f"# Assessment & Rubric ({assessment_priority}) — {context_topic}\n\n"
        f"- **Checkpoint A — Exit Ticket (10 pts):** 1 conceptual visual model + 1 estimation-bound check aligned to `{standard_code}`.\n"
        f"- **Checkpoint B — Error-Audit & Transfer Rubric (20 pts):** Evaluates accuracy, visual explanation, and future-ready verification.\n"
        f"- **Accessibility & Accommodations:** Oral/visual response parity, dyslexia-friendly spacing, honoring: {restrictions or 'standard classroom rules'}."
    )

    answer_key = (
        f"# Verified Answer Key & Exemplar Justifications: {context_topic}\n\n"
        f"- **Item 1 Exemplar:** Valid estimation bound prior to calculation + proportional visual model + clear units.\n"
        f"- **Item 2 Exemplar:** Any 3 mathematically valid deductions earn full credit.\n"
        f"- **Item 3 Exemplar ('Spot-the-Bot-Mistake'):** Identifies the unit/assumption error and supplies a counter-example.\n"
        f"- **Item 4 Exemplar:** Demonstrates invariant reasoning via before-and-after bar diagrams."
    )

    design_recommendations = (
        f"# Design, UX & Visual Layout Recommendations\n\n"
        f"- **Colorblind-Safe Palette:** Okabe-Ito high-contrast tokens (>= 4.5:1 WCAG AA).\n"
        f"- **Cognitive Load Cap:** Keep each slide/card <= 35 words with progressive disclosure.\n"
        f"- **Print & Digital Readiness:** 11pt+ sans-serif typography, 1.5x line height, generous boxed sketch spaces."
    )

    justification_matrix = [
        {
            "section": "Country Standard & 1–2 Year Future Proofing",
            "decision": f"Mapped to {standard_code} with AI-era estimation & verification habits.",
            "justification": f"Satisfies {country} compliance while preparing learners for 2026–2028 algorithmic/data workflows.",
        },
        {
            "section": "Cross-Country 'Butter on Top' Concept",
            "decision": f"Added {butter['title']} ({butter['originCountries']}).",
            "justification": f"{butter['whyMissingLocally']} {butter['credibilityImpact']}",
        },
        {
            "section": "Session Timeboxing & Kid Enjoyment",
            "decision": f"Structured {session_minutes} min into 6 interactive bursts themed '{age_profile['enjoymentTheme']}'.",
            "justification": f"{age_profile['cognitiveGuard']} Prevents fatigue and increases active participation.",
        },
        {
            "section": "Unconventional Reviewer-Wow Layer",
            "decision": "Included Productive Failure, Goal-Free Prompts, and Spot-the-Bot-Mistake.",
            "justification": "Backed by Manu Kapur & John Sweller research—drives deeper transfer than standard lecture-then-drill.",
        },
        {
            "section": "Restrictions & Supporting Context",
            "decision": "; ".join(adaptations),
            "justification": "Ensures zero friction under real classroom/device/learner constraints.",
        },
    ]

    return {
        "inputs": user_input,
        "standardCode": standard_code,
        "meta": {
            "title": f"{context_topic} — {country} ({age_profile['label']})",
            "topic": context_topic,
            "subject": "Mathematics",
            "gradeLevel": age_profile["label"],
            "targetCountry": country,
            "standardFramework": c_profile["framework"],
            "standardCode": standard_code,
            "sessionLengthMinutes": session_minutes,
            "horizonYears": horizon_years,
            "priorKnowledge": prior_level,
            "deliveryFormat": class_format,
            "availableTools": tools,
            "assessmentPriority": assessment_priority,
            "additionalContext": restrictions,
            "mode": "local",
        },
        "timeboxes": blocks,
        "butterOnTop": butter,
        "unconventionalGems": gems,
        "webResearch": research,
        "justificationMatrix": justification_matrix,
        "orchestratorPackage": {
            "title": f"{context_topic} ({country}, {age_profile['label']})",
            "subject": "Mathematics",
            "gradeLevel": age_profile["label"],
            "standards": [f"{country}: {standard_code}"],
            "targetHorizonYears": horizon_years,
            "content": {
                "lessonPlan": lesson_plan,
                "teacherGuide": teacher_guide,
                "practiceItems": practice_items,
                "assessment": assessment,
                "answerKey": answer_key,
                "designRecommendations": design_recommendations,
            },
            "assets": {
                "pdf": f"Exported 6-page Student Activity & Teacher Guide PDF for '{context_topic}' ({country}). 11pt sans-serif typography, 0.75in margins, boxed answer space, tagged H1–H3 accessibility headings, 300 DPI.",
                "images": f"3 labeled high-contrast diagrams with alt-text: (1) Concrete-to-Pictorial '{butter['title']}' model; (2) Diverse {age_profile['label']} classroom scene; (3) 'Spot-the-Bot-Mistake' comparison card.",
                "figma": f"Figma board for '{context_topic}': 12-column responsive grid, WCAG AA contrast tokens, keyboard tab order annotated, 6-phase interactive session stepper ({session_minutes} min).",
            },
        },
    }


def _generate_with_ai(
    *,
    user_input: dict[str, Any],
    country: str,
    c_profile: dict[str, Any],
    age_profile: dict[str, Any],
    standard_code: str,
    butter: dict[str, str],
    blocks: list[dict[str, Any]],
    research: dict[str, Any],
    effective_mode: str,
    llm_config: dict[str, Any],
) -> dict[str, Any]:
    system_prompt = (
        "You are an elite International Mathematics Curriculum Architect & Pedagogical Researcher. "
        "Create a 1–2 year future-proof Mathematics planner aligned to the target country's standard, "
        "full of kids' enjoyment, practical explanations, a 'Butter on Top' concept borrowed from another country, "
        "unconventional reviewer-wow insights grounded in the web research, and explicit JUSTIFICATION for every content block. "
        "Return ONLY valid JSON with keys: "
        '"content": {"lessonPlan", "teacherGuide", "practiceItems", "assessment", "answerKey", "designRecommendations"}, '
        '"justificationMatrix": [{"section", "decision", "justification"}].'
    )
    user_payload = {
        "userInput": user_input,
        "countryStandard": {"country": country, "framework": c_profile["framework"], "code": standard_code},
        "ageProfile": age_profile,
        "suggestedCrossCountryButter": butter,
        "timeboxes": blocks,
        "webResearchFindings": research["findings"],
    }
    raw = invoke_chat_completion(
        system_prompt,
        json.dumps(user_payload, indent=2),
        mode=effective_mode,
        llm_config=llm_config,
        temperature=0.35,
    )
    parsed = extract_json_object(raw)
    base = generate_justified_math_planner(user_input, mode="local")
    if isinstance(parsed.get("content"), dict):
        for k in base["orchestratorPackage"]["content"]:
            if k in parsed["content"] and str(parsed["content"][k]).strip():
                base["orchestratorPackage"]["content"][k] = str(parsed["content"][k])
    if isinstance(parsed.get("justificationMatrix"), list) and parsed["justificationMatrix"]:
        base["justificationMatrix"] = parsed["justificationMatrix"]
    base["meta"]["mode"] = effective_mode
    return base
