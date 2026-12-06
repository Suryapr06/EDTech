"""Tool 4: Planner / LXD Curriculum Mapping, Pacing, Rigor, Engagement, Data & Rich Lesson Content Engine."""

from __future__ import annotations

from typing import Any

from edtech_core.lxd_knowledge import K8_SKILL_GRAPH, SKILL_BY_ID


def _downstream_dependents(skill_id: str) -> set[str]:
    dependents: set[str] = set()
    frontier = [skill_id]
    while frontier:
        cur = frontier.pop()
        for sk in K8_SKILL_GRAPH:
            if cur in sk["prerequisites"] and sk["id"] not in dependents:
                dependents.add(sk["id"])
                frontier.append(sk["id"])
    return dependents


def _build_lesson_timeboxes(dur: int, inst: int, prac: int) -> list[dict[str, Any]]:
    dur = max(20, dur)
    inst = min(dur - 8, max(4, inst))
    prac = min(dur - inst - 4, max(6, prac))
    remaining = max(4, dur - inst - prac)
    hook = max(2, round(remaining * 0.35))
    exit_t = max(2, remaining - hook)
    diff = dur - (hook + inst + prac + exit_t)
    prac += diff
    return [
        {"phase": "Prerequisite Bridge & Hook", "minutes": hook, "color": "#a855f7"},
        {"phase": "Guided Concept (CPA)", "minutes": inst, "color": "#4f8cff"},
        {"phase": "Interactive Practice & Differentiation", "minutes": prac, "color": "#10b981"},
        {"phase": "Formative Exit Ticket", "minutes": exit_t, "color": "#f59e0b"},
    ]


def _render_lesson_content(idx: int, lsn: dict[str, Any], fallback_skill_id: str | None) -> dict[str, Any]:
    skill_id = str(lsn.get("skillId") or fallback_skill_id or "g3_unit_fractions")
    sk = SKILL_BY_ID.get(skill_id) or K8_SKILL_GRAPH[0]
    dur = max(20, int(lsn.get("durationMinutes", sk.get("typicalMinutes", 45))))
    inst = max(0, int(lsn.get("instructionMinutes", round(dur * 0.28))))
    prac = max(0, int(lsn.get("practiceMinutes", round(dur * 0.52))))
    prereq_names = [SKILL_BY_ID[p]["name"] for p in sk["prerequisites"] if p in SKILL_BY_ID]

    return {
        "lessonIndex": idx + 1,
        "id": lsn.get("id") or f"lsn-{idx+1}",
        "title": lsn.get("title") or sk["name"],
        "skillId": sk["id"],
        "skillName": sk["name"],
        "grade": "K" if sk["grade"] == 0 else str(sk["grade"]),
        "domain": sk["domain"],
        "standardCode": sk["standardCode"],
        "durationMinutes": dur,
        "instructionMinutes": inst,
        "practiceMinutes": prac,
        "activityType": lsn.get("activityType") or "Manipulative",
        "dokLevel": str(lsn.get("dokLevel") or sk["exitTicket"]["dok"]),
        "hasRemediation": bool(lsn.get("hasRemediation", True)),
        "hasEnrichment": bool(lsn.get("hasEnrichment", True)),
        "isRemediationLesson": bool(lsn.get("isRemediationLesson", False)),
        "timeboxes": _build_lesson_timeboxes(dur, inst, prac),
        "prerequisiteBridge": (
            f"Activate prior mastery of: {', '.join(prereq_names)}."
            if prereq_names
            else "Foundational entry skill — start directly with concrete manipulatives."
        ),
        "objective": sk["objective"],
        "cpa": {"concrete": sk["cpaConcrete"], "pictorial": sk["cpaPictorial"], "abstract": sk["cpaAbstract"]},
        "interactiveActivity": sk["interactiveActivity"],
        "remediationBlock": sk["remediationBlock"],
        "enrichmentBlock": sk["enrichmentBlock"],
        "commonMisconceptions": sk["commonMisconceptions"],
        "exitTicket": sk["exitTicket"],
        "visualType": sk.get("visualType", "number_line"),
        "visualParams": sk.get("visualParams", {}),
    }


def analyze_curriculum_plan(plan: dict[str, Any]) -> dict[str, Any]:
    skill_seq = [str(s) for s in (plan.get("skillSequence") or []) if str(s) in SKILL_BY_ID]
    lessons = plan.get("lessons") or []
    perf_data = plan.get("performanceData") or []

    sequence_issues: list[dict[str, Any]] = []
    pos_map = {sid: idx for idx, sid in enumerate(skill_seq)}
    graph_nodes: list[dict[str, Any]] = []
    graph_edges: list[dict[str, Any]] = []

    for idx, sid in enumerate(skill_seq):
        sk = SKILL_BY_ID[sid]
        node_status = "ok"
        for prereq in sk["prerequisites"]:
            p_sk = SKILL_BY_ID.get(prereq)
            p_name = p_sk["name"] if p_sk else prereq
            if prereq not in pos_map:
                node_status = "error"
                sequence_issues.append(
                    {
                        "severity": "Critical",
                        "skillId": sid,
                        "skillName": sk["name"],
                        "issue": f"Missing prerequisite skill '{p_name}' ({prereq}).",
                        "fix": f"Insert '{p_name}' before '{sk['name']}' or click Auto-Fix Sequence.",
                    }
                )
                graph_edges.append({"from": prereq, "fromLabel": p_name, "to": sid, "toLabel": sk["name"], "status": "missing"})
            elif pos_map[prereq] > idx:
                node_status = "error"
                sequence_issues.append(
                    {
                        "severity": "Critical",
                        "skillId": sid,
                        "skillName": sk["name"],
                        "issue": f"Out-of-order dependency: '{sk['name']}' (step {idx+1}) appears before '{p_name}' (step {pos_map[prereq]+1}).",
                        "fix": f"Move '{p_name}' earlier than '{sk['name']}'.",
                    }
                )
                graph_edges.append({"from": prereq, "fromLabel": p_name, "to": sid, "toLabel": sk["name"], "status": "outOfOrder"})
            else:
                graph_edges.append({"from": prereq, "fromLabel": p_name, "to": sid, "toLabel": sk["name"], "status": "satisfied"})
        if idx > 0:
            prev = SKILL_BY_ID[skill_seq[idx - 1]]
            if sk["grade"] - prev["grade"] > 2:
                if node_status == "ok":
                    node_status = "warn"
                sequence_issues.append(
                    {
                        "severity": "Major",
                        "skillId": sid,
                        "skillName": sk["name"],
                        "issue": f"Sharp grade-level jump from Grade {prev['grade']} ('{prev['name']}') to Grade {sk['grade']} ('{sk['name']}').",
                        "fix": "Add bridge lessons covering intermediate grade representations.",
                    }
                )
        graph_nodes.append(
            {
                "step": idx + 1,
                "id": sid,
                "name": sk["name"],
                "grade": "K" if sk["grade"] == 0 else str(sk["grade"]),
                "gradeNum": sk["grade"],
                "domain": sk["domain"],
                "standardCode": sk["standardCode"],
                "status": node_status,
            }
        )

    total_dur = 0
    total_inst = 0
    total_prac = 0
    dok_counts = {"1": 0, "2": 0, "3": 0}
    pacing_alerts: list[str] = []
    passive_types = {"worksheet", "drill", "lecture", "slides", "passive quiz"}
    passive_streak = 0
    max_passive_streak = 0
    remediation_count = 0
    enrichment_count = 0
    rendered_lessons: list[dict[str, Any]] = []

    for idx, lsn in enumerate(lessons):
        fallback_sk = skill_seq[min(idx, len(skill_seq) - 1)] if skill_seq else "g3_unit_fractions"
        rendered = _render_lesson_content(idx, lsn, fallback_sk)
        rendered_lessons.append(rendered)

        dur = rendered["durationMinutes"]
        inst = rendered["instructionMinutes"]
        prac = rendered["practiceMinutes"]
        total_dur += dur
        total_inst += inst
        total_prac += prac

        dok = rendered["dokLevel"]
        if dok in dok_counts:
            dok_counts[dok] += 1
        if rendered["hasRemediation"]:
            remediation_count += 1
        if rendered["hasEnrichment"]:
            enrichment_count += 1

        if inst + prac > dur:
            pacing_alerts.append(f"Lesson {idx+1} ('{rendered['title']}'): instruction + practice ({inst + prac}m) exceeds total duration ({dur}m).")
        if inst / dur > 0.45:
            pacing_alerts.append(f"Lesson {idx+1} ('{rendered['title']}'): heavy direct instruction ({round(100 * inst / dur)}% > 45%); risks passive fatigue.")

        if str(rendered["activityType"]).strip().lower() in passive_types:
            passive_streak += 1
            max_passive_streak = max(max_passive_streak, passive_streak)
        else:
            passive_streak = 0

    inst_pct = round(100 * total_inst / max(1, total_dur), 1)
    prac_pct = round(100 * total_prac / max(1, total_dur), 1)
    total_lessons = len(lessons)

    engagement_alerts: list[str] = []
    if max_passive_streak >= 3:
        engagement_alerts.append(f"Curriculum Fatigue Risk: {max_passive_streak} consecutive passive lessons without Concrete-Pictorial or interactive activities.")
    elif max_passive_streak == 2:
        engagement_alerts.append("Moderate Fatigue Warning: 2 passive blocks in a row — insert a Manipulative, Bar Model, or Partner Game next.")
    if total_lessons > 0 and remediation_count < total_lessons:
        pacing_alerts.append(f"Remediation missing on {total_lessons - remediation_count} of {total_lessons} lesson(s).")
    if total_lessons > 0 and enrichment_count < total_lessons:
        pacing_alerts.append(f"Enrichment missing on {total_lessons - enrichment_count} of {total_lessons} lesson(s).")

    dok_total = max(1, sum(dok_counts.values()))
    dok_dist = {
        "dok1Pct": round(100 * dok_counts["1"] / dok_total, 1),
        "dok2Pct": round(100 * dok_counts["2"] / dok_total, 1),
        "dok3Pct": round(100 * dok_counts["3"] / dok_total, 1),
    }
    rigor_alerts: list[str] = []
    if total_lessons > 0 and dok_dist["dok1Pct"] > 60:
        rigor_alerts.append(f"Low Cognitive Rigor: {dok_dist['dok1Pct']}% of lessons are DOK-1 recall/procedural; target <= 40%.")
    if total_lessons > 0 and dok_counts["3"] == 0:
        rigor_alerts.append("Missing DOK-3 strategic reasoning / non-routine problem-solving lessons.")

    covered_skill_ids = {r["skillId"] for r in rendered_lessons}
    skill_coverage = []
    for sid in skill_seq:
        sk = SKILL_BY_ID[sid]
        matching = [r for r in rendered_lessons if r["skillId"] == sid]
        skill_coverage.append(
            {
                "skillId": sid,
                "skillName": sk["name"],
                "standardCode": sk["standardCode"],
                "lessonCount": len(matching),
                "covered": len(matching) > 0,
                "dokLevels": sorted({r["dokLevel"] for r in matching}),
            }
        )
    uncovered = [c["skillName"] for c in skill_coverage if not c["covered"]]
    if uncovered:
        rigor_alerts.append(f"Mapped skills without dedicated lessons: {', '.join(uncovered)}.")

    priorities: list[dict[str, Any]] = []
    for row in perf_data:
        sid = str(row.get("skillId", ""))
        acc = max(0.0, min(100.0, float(row.get("accuracyPct", 70))))
        attempts = max(1, int(row.get("attempts", 30)))
        sk = SKILL_BY_ID.get(sid)
        downstream = _downstream_dependents(sid) if sk else set()
        impact_score = round((100.0 - acc) * (1.0 + 0.22 * len(downstream)), 1)
        recommendation = (
            "Immediate Tier-2 Concrete Remediation + Prerequisite Check"
            if acc < 60
            else ("Targeted Small-Group Error Audit" if acc < 78 else "Enrichment / Transfer Stretch")
        )
        priorities.append(
            {
                "skillId": sid,
                "skillName": sk["name"] if sk else sid,
                "standardCode": sk["standardCode"] if sk else "Custom",
                "accuracyPct": acc,
                "attempts": attempts,
                "downstreamBlockedCount": len(downstream),
                "impactScore": impact_score,
                "recommendation": recommendation,
                "inCurrentUnit": sid in covered_skill_ids,
            }
        )
    priorities.sort(key=lambda r: r["impactScore"], reverse=True)

    crit_seq = len([i for i in sequence_issues if i["severity"] == "Critical"])
    maj_seq = len([i for i in sequence_issues if i["severity"] == "Major"])
    penalty = crit_seq * 18 + maj_seq * 8 + len(pacing_alerts) * 6 + (16 if max_passive_streak >= 3 else (6 if max_passive_streak == 2 else 0)) + len(rigor_alerts) * 8
    lxd_score = max(0, min(100, 100 - penalty))

    weak_data_count = sum(1 for p in priorities if p["accuracyPct"] < 65)
    pillar_statuses = {
        "curriculum_mapping": "Pass" if crit_seq == 0 and maj_seq == 0 else "Action Needed",
        "pacing": "Pass" if len(pacing_alerts) == 0 else "Action Needed",
        "assessment_planning": "Pass" if len(rigor_alerts) == 0 else "Action Needed",
        "engagement": "Pass" if max_passive_streak <= 1 else ("Watch" if max_passive_streak == 2 else "Action Needed"),
        "data_challenges": "Pass" if weak_data_count == 0 else f"{weak_data_count} Weak Standard(s)",
    }

    q_bank = list(plan.get("questionBank") or [])
    if not q_bank and rendered_lessons:
        for lsn in rendered_lessons:
            et = lsn["exitTicket"]
            correct = et["correctOption"]
            feedback = {
                k: (
                    f"Awesome job! {et['misconceptionNote']}"
                    if k == correct
                    else f"Good try! Watch out for: {lsn['commonMisconceptions'][0] if lsn['commonMisconceptions'] else 'check the visual model.'}"
                )
                for k in et["options"]
            }
            q_bank.append(
                {
                    "id": f"qb-{lsn['id']}",
                    "skillId": lsn["skillId"],
                    "skillName": lsn["skillName"],
                    "grade": lsn["grade"],
                    "standardCode": lsn["standardCode"],
                    "dok": et["dok"],
                    "themeEmoji": "✨",
                    "kidBadge": f"✨ Lesson {lsn['lessonIndex']} Check",
                    "prompt": et["prompt"],
                    "options": et["options"],
                    "correctOption": correct,
                    "optionFeedback": feedback,
                    "kidHint": lsn["cpa"]["pictorial"],
                    "visualType": lsn["visualType"],
                    "visualParams": lsn["visualParams"],
                }
            )

    return {
        "lxdScore": lxd_score,
        "pillarStatuses": pillar_statuses,
        "sequenceValid": crit_seq == 0,
        "sequenceIssues": sequence_issues,
        "dependencyGraph": {"nodes": graph_nodes, "edges": graph_edges},
        "skillCoverage": skill_coverage,
        "pacingSummary": {
            "lessonCount": total_lessons,
            "totalMinutes": total_dur,
            "instructionPct": inst_pct,
            "practicePct": prac_pct,
            "remediationCoverage": f"{remediation_count}/{total_lessons}",
            "enrichmentCoverage": f"{enrichment_count}/{total_lessons}",
            "alerts": pacing_alerts,
        },
        "engagementSummary": {
            "maxPassiveStreak": max_passive_streak,
            "fatigueRisk": "High" if max_passive_streak >= 3 else ("Moderate" if max_passive_streak == 2 else "Low"),
            "alerts": engagement_alerts,
        },
        "rigorSummary": {**dok_dist, "alerts": rigor_alerts},
        "dataPriorities": priorities,
        "renderedLessons": rendered_lessons,
        "questionBank": q_bank,
    }


def auto_fix_curriculum_plan(plan: dict[str, Any]) -> dict[str, Any]:
    fixed = dict(plan)
    raw_seq = [str(s) for s in (plan.get("skillSequence") or []) if str(s) in SKILL_BY_ID]
    expanded: list[str] = []
    visited: set[str] = set()

    def visit(sid: str) -> None:
        if sid in visited or sid not in SKILL_BY_ID:
            return
        visited.add(sid)
        for p in SKILL_BY_ID[sid]["prerequisites"]:
            visit(p)
        expanded.append(sid)

    for sid in raw_seq:
        visit(sid)
    fixed["skillSequence"] = expanded

    interactive_cycle = ["Manipulative", "Bar Model", "Error Audit", "Partner Game"]
    passive_types = {"worksheet", "drill", "lecture", "slides", "passive quiz"}
    old_lessons = list(plan.get("lessons") or [])
    new_lessons: list[dict[str, Any]] = []

    for idx, lsn in enumerate(old_lessons):
        nl = dict(lsn)
        dur = max(40, int(nl.get("durationMinutes", 45)))
        nl["durationMinutes"] = dur
        nl["instructionMinutes"] = min(int(nl.get("instructionMinutes", 14)), round(dur * 0.30))
        nl["practiceMinutes"] = max(int(nl.get("practiceMinutes", 24)), round(dur * 0.52))
        if str(nl.get("activityType", "")).lower() in passive_types:
            nl["activityType"] = interactive_cycle[idx % len(interactive_cycle)]
        nl["hasRemediation"] = True
        nl["hasEnrichment"] = True
        new_lessons.append(nl)

    covered = {l.get("skillId") for l in new_lessons}
    for sid in expanded:
        if sid not in covered:
            sk = SKILL_BY_ID[sid]
            dur = sk["typicalMinutes"]
            new_lessons.append(
                {
                    "id": f"lsn-auto-{sid}",
                    "skillId": sid,
                    "title": f"{sk['name']} (CPA Bridge)",
                    "durationMinutes": dur,
                    "instructionMinutes": round(dur * 0.28),
                    "practiceMinutes": round(dur * 0.54),
                    "activityType": interactive_cycle[len(new_lessons) % len(interactive_cycle)],
                    "dokLevel": str(sk["exitTicket"]["dok"]),
                    "hasRemediation": True,
                    "hasEnrichment": True,
                }
            )

    seq_order = {sid: i for i, sid in enumerate(expanded)}
    new_lessons.sort(key=lambda l: seq_order.get(str(l.get("skillId")), 999))

    if new_lessons and not any(str(l.get("dokLevel")) == "3" for l in new_lessons):
        new_lessons[-1]["dokLevel"] = "3"
        new_lessons[-1]["activityType"] = "Error Audit"

    fixed["lessons"] = new_lessons
    return fixed


def insert_remediation_lesson(plan: dict[str, Any], skill_id: str) -> dict[str, Any]:
    if skill_id not in SKILL_BY_ID:
        raise ValueError(f"Unknown skillId '{skill_id}'.")
    sk = SKILL_BY_ID[skill_id]
    updated = dict(plan)

    seq = list(updated.get("skillSequence") or [])
    for p in sk["prerequisites"]:
        if p not in seq:
            seq.insert(0, p)
    if skill_id not in seq:
        seq.insert(0, skill_id)
    updated["skillSequence"] = seq

    lessons = list(updated.get("lessons") or [])
    rem_lesson = {
        "id": f"lsn-rem-{skill_id}-{len(lessons)+1}",
        "skillId": skill_id,
        "title": f"Tier-2 Remediation: {sk['name']}",
        "durationMinutes": 45,
        "instructionMinutes": 11,
        "practiceMinutes": 26,
        "activityType": "Manipulative",
        "dokLevel": "2",
        "hasRemediation": True,
        "hasEnrichment": True,
        "isRemediationLesson": True,
    }
    lessons.insert(0, rem_lesson)
    updated["lessons"] = lessons
    return updated


def build_orchestrator_bundle_from_unit(unit: dict[str, Any], analysis: dict[str, Any]) -> dict[str, Any]:
    """Package a K-8 LXD Unit Blueprint into the 14-Agent Orchestrator schema."""
    title = str(unit.get("title") or "K-8 Math LXD Unit Blueprint")
    grade_band = str(unit.get("gradeBand") or "Grades K–8")
    standards = list(unit.get("standards") or ["CCSS-M K-8"])
    lessons = analysis.get("renderedLessons") or []

    lesson_md = [
        f"# {title}\n",
        f"- **Grade Band:** {grade_band}",
        f"- **LXD Health Score:** {analysis.get('lxdScore')}/100",
        "- **Future-Ready Transfer & AI Inquiry:** Every lesson includes a real-world transfer task, Spot-the-Bot critical thinking audit, and collaborative hook.\n",
    ]
    teacher_md = [
        "# Teacher Facilitation, CPA, Differentiation & Accessibility Guide\n",
        "- **Scaffolds & Intervention:** Provide sentence frames, concrete manipulatives, and Tier-2 intervention steps; offer Tier-3 extension tasks.",
        "- **Accessibility:** Pair all visual models with descriptive alt-text and oral language supports.\n",
    ]
    practice_md = ["# Interactive Learning Activities & Numbered Practice\n"]
    assess_md = [
        "# Exit Tickets, Rubric & DOK Assessment Blueprint\n",
        "- **Formative Mastery Rubric:** Criteria evaluate conceptual reasoning (DOK-2/3), visual model accuracy, and skill transfer.\n",
    ]
    answer_md = ["# Exit Ticket Answer Keys, Calculations & Misconception Notes\n"]

    for idx, lsn in enumerate(lessons):
        tb_str = " | ".join(f"{tb['phase']}: {tb['minutes']}m" for tb in lsn["timeboxes"])
        lesson_md.append(
            f"## Lesson {lsn['lessonIndex']}: {lsn['title']} ({lsn['durationMinutes']} min — {lsn['standardCode']})\n"
            f"- **Objective:** {lsn['objective']}\n"
            f"- **Prerequisite Bridge & Hook:** {lsn['prerequisiteBridge']}\n"
            f"- **Timeboxes:** {tb_str}\n"
            f"- **Collaborative Activity Modality:** {lsn['activityType']} (DOK-{lsn['dokLevel']}) with peer think-pair-share.\n"
        )
        teacher_md.append(
            f"## Lesson {lsn['lessonIndex']}: {lsn['title']}\n"
            f"- **Concrete:** {lsn['cpa']['concrete']}\n"
            f"- **Pictorial:** {lsn['cpa']['pictorial']}\n"
            f"- **Abstract:** {lsn['cpa']['abstract']}\n"
            f"- **Tier-2 Remediation:** {lsn['remediationBlock']}\n"
            f"- **Tier-3 Enrichment:** {lsn['enrichmentBlock']}\n"
        )
        practice_md.append(f"{idx+1}. **Lesson {lsn['lessonIndex']} ({lsn['activityType']}):** {lsn['interactiveActivity']}\n")
        et = lsn["exitTicket"]
        opts = "\n".join(f"- **{k}:** {v}" for k, v in et["options"].items())
        assess_md.append(f"## Lesson {lsn['lessonIndex']} Exit Ticket (DOK-{et['dok']} — {lsn['standardCode']})\n{et['prompt']}\n\n{opts}\n")
        answer_md.append(f"## Lesson {lsn['lessonIndex']} Key: **{et['correctOption']}**\n- **Criteria & Misconception Note:** {et['misconceptionNote']}\n")

    return {
        "title": title,
        "subject": "Mathematics",
        "gradeLevel": grade_band,
        "standards": standards,
        "targetHorizonYears": 3,
        "content": {
            "lessonPlan": "\n".join(lesson_md),
            "teacherGuide": "\n".join(teacher_md),
            "practiceItems": "\n".join(practice_md),
            "assessment": "\n".join(assess_md),
            "answerKey": "\n".join(answer_md),
            "designRecommendations": "Use colorblind-safe Okabe-Ito visual palettes, WCAG 2.1 AA >=4.5:1 contrast, <=35 words per slide, and explicit 1.5x line height.",
        },
        "assets": {
            "pdf": f"Exported Student & Teacher Packet PDF for '{title}'. 11pt sans-serif typography, 0.75in margins, 4-line boxed answer space, tagged headings (H1-H3), 300 DPI.",
            "images": f"High-contrast labeled SVG/PNG math models for '{title}' with descriptive alt-text and inclusive K-8 illustrations.",
            "figma": f"Figma K-8 LXD Interactive Flow for '{title}': 12-column responsive grid, clear visual hierarchy, keyboard tab order, WCAG AA contrast tokens.",
        },
    }
