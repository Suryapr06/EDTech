"""Tool 4: Planner Thought-to-Curriculum Generator + Kid-Level Graphical Question Bank & Standalone HTML/PDF Renderer."""

from __future__ import annotations

import html
import json
import re
from typing import Any

from edtech_core.lxd_knowledge import K8_SKILL_GRAPH, SKILL_BY_ID

THEME_SETTINGS: dict[str, dict[str, str]] = {
    "Bakery & Recipe Lab": {
        "emoji": "🧁",
        "accent": "#f59e0b",
        "contextNoun": "cupcakes and measuring cups",
        "hookPrefix": "Chef Maya needs help scaling recipes accurately in the school bakery.",
    },
    "Space Explorer": {
        "emoji": "🚀",
        "accent": "#4f8cff",
        "contextNoun": "fuel cells and star-map coordinates",
        "hookPrefix": "Commander Leo is calibrating rocket fuel and flight paths for Mars Base.",
    },
    "Sports & Playground": {
        "emoji": "⚽",
        "accent": "#10b981",
        "contextNoun": "field laps and team scoreboards",
        "hookPrefix": "Coach Sam is planning fair field zones and team relay distances.",
    },
    "Animal Rescue": {
        "emoji": "🐾",
        "accent": "#a855f7",
        "contextNoun": "habitat enclosures and treat packs",
        "hookPrefix": "Ranger Priya is organizing equal food portions and rescue pens.",
    },
}


def _detect_domain(thoughts: str, requested_domain: str) -> str:
    if requested_domain and requested_domain != "Auto":
        return requested_domain
    t = thoughts.lower()
    if any(w in t for w in ["fraction", "half", "quarter", "denominator", "numerator", "pizza", "strip", "benchmark"]):
        return "Fractions"
    if any(w in t for w in ["triangle", "angle", "area", "perimeter", "polygon", "geometry", "shape", "pythagorean"]):
        return "Geometry"
    if any(w in t for w in ["mental", "speed", "compensation", "make a ten", "make-a-ten", "friendly number"]):
        return "Speed / Mental Math"
    if any(w in t for w in ["word problem", "story", "ratio", "rate", "percent", "multi-step"]):
        return "Word Problems"
    return "Number Sense"


def _grade_to_int(grade: str | int) -> int:
    s = str(grade).strip().upper()
    if s in ("K", "0"):
        return 0
    m = re.search(r"\d+", s)
    return max(0, min(8, int(m.group(0)))) if m else 4


def _expand_with_prereqs(target_ids: list[str]) -> list[str]:
    ordered: list[str] = []
    seen: set[str] = set()

    def visit(sid: str) -> None:
        if sid in seen or sid not in SKILL_BY_ID:
            return
        seen.add(sid)
        for p in SKILL_BY_ID[sid]["prerequisites"]:
            visit(p)
        ordered.append(sid)

    for sid in target_ids:
        visit(sid)
    return ordered


def _build_question_bank_for_skills(
    skill_ids: list[str],
    kid_theme: str,
    thoughts: str,
    target_count: int = 4,
) -> list[dict[str, Any]]:
    theme = THEME_SETTINGS.get(kid_theme, THEME_SETTINGS["Bakery & Recipe Lab"])
    bank: list[dict[str, Any]] = []

    for idx, sid in enumerate(skill_ids):
        sk = SKILL_BY_ID[sid]
        et = sk["exitTicket"]
        correct = et["correctOption"]
        feedback = {}
        for opt_key in et["options"]:
            if opt_key == correct:
                feedback[opt_key] = f"Awesome job! {et['misconceptionNote']}"
            else:
                mis = sk["commonMisconceptions"][0] if sk["commonMisconceptions"] else "Check the visual model carefully."
                feedback[opt_key] = f"Good try! Watch out for this common slip: {mis}"

        bank.append(
            {
                "id": f"qb-{sid}-{idx+1}",
                "skillId": sid,
                "skillName": sk["name"],
                "grade": "K" if sk["grade"] == 0 else str(sk["grade"]),
                "standardCode": sk["standardCode"],
                "dok": et["dok"],
                "themeEmoji": theme["emoji"],
                "kidBadge": f"{theme['emoji']} Level {idx + 1} Challenge",
                "prompt": et["prompt"],
                "options": dict(et["options"]),
                "correctOption": correct,
                "optionFeedback": feedback,
                "kidHint": f"Think about {theme['contextNoun']}: {sk['cpaPictorial']}",
                "visualType": sk.get("visualType", "number_line"),
                "visualParams": sk.get("visualParams", {}),
            }
        )
        if len(bank) >= target_count:
            break

    if len(bank) < target_count and skill_ids:
        lead_sk = SKILL_BY_ID[skill_ids[-1]]
        note_snippet = thoughts.strip()[:90]
        bank.append(
            {
                "id": f"qb-theme-{lead_sk['id']}",
                "skillId": lead_sk["id"],
                "skillName": lead_sk["name"],
                "grade": "K" if lead_sk["grade"] == 0 else str(lead_sk["grade"]),
                "standardCode": lead_sk["standardCode"],
                "dok": 3,
                "themeEmoji": theme["emoji"],
                "kidBadge": f"{theme['emoji']} Boss Transfer Check",
                "prompt": f"{theme['hookPrefix']} Using {lead_sk['name'].lower()}, which approach best solves ({note_snippet or lead_sk['objective']})?",
                "options": {
                    "A": f"Model with {lead_sk['cpaConcrete'][:65]}...",
                    "B": "Guess from keywords without drawing a model",
                    "C": "Skip checking prerequisites and compute fast",
                    "D": "Use unequal parts to save time",
                },
                "correctOption": "A",
                "optionFeedback": {
                    "A": "Spot on! Starting with a concrete/visual model builds lasting mastery.",
                    "B": "Not quite — keywords alone often trick us without a visual model!",
                    "C": "Almost — skipping models can hide regrouping or partition mistakes.",
                    "D": "Careful! Equal-sized models are essential for accurate math reasoning.",
                },
                "kidHint": f"Use {lead_sk['cpaPictorial']}",
                "visualType": lead_sk.get("visualType", "bar_model"),
                "visualParams": lead_sk.get("visualParams", {}),
            }
        )

    return bank


def generate_unit_from_thoughts(payload: dict[str, Any]) -> dict[str, Any]:
    thoughts = str(payload.get("thoughts") or "").strip()
    if not thoughts:
        thoughts = "Help students build conceptual understanding using visual models before symbolic rules, avoiding rote drills."

    grade_num = _grade_to_int(payload.get("grade", "4"))
    domain = _detect_domain(thoughts, str(payload.get("domain") or "Auto"))
    kid_theme = str(payload.get("kidTheme") or "Bakery & Recipe Lab")
    duration = max(25, min(120, int(payload.get("durationMinutes") or 50)))
    lesson_cap = max(2, min(5, int(payload.get("lessonCount") or 3)))
    q_count = max(2, min(6, int(payload.get("questionCount") or 4)))

    domain_matches = [s for s in K8_SKILL_GRAPH if s["domain"] == domain and abs(s["grade"] - grade_num) <= 2]
    if not domain_matches:
        domain_matches = [s for s in K8_SKILL_GRAPH if abs(s["grade"] - grade_num) <= 1] or K8_SKILL_GRAPH[:3]

    domain_matches.sort(key=lambda s: (abs(s["grade"] - grade_num), s["grade"]))
    anchor_ids = [s["id"] for s in domain_matches[:2]]
    full_seq = _expand_with_prereqs(anchor_ids)
    lesson_skills = full_seq[-lesson_cap:]
    interactive_cycle = ["Manipulative", "Bar Model", "Error Audit", "Partner Game"]
    theme = THEME_SETTINGS.get(kid_theme, THEME_SETTINGS["Bakery & Recipe Lab"])

    lessons: list[dict[str, Any]] = []
    for idx, sid in enumerate(lesson_skills):
        sk = SKILL_BY_ID[sid]
        dok = "3" if idx == len(lesson_skills) - 1 else str(sk["exitTicket"]["dok"])
        act = "Error Audit" if idx == len(lesson_skills) - 1 else interactive_cycle[idx % len(interactive_cycle)]
        lessons.append(
            {
                "id": f"lsn-gen-{idx+1}",
                "skillId": sid,
                "title": f"{theme['emoji']} {sk['name']}",
                "durationMinutes": duration,
                "instructionMinutes": round(duration * 0.28),
                "practiceMinutes": round(duration * 0.52),
                "activityType": act,
                "dokLevel": dok,
                "hasRemediation": True,
                "hasEnrichment": True,
            }
        )

    standards = sorted({SKILL_BY_ID[sid]["standardCode"] for sid in full_seq})
    grades_present = sorted({SKILL_BY_ID[sid]["grade"] for sid in lesson_skills})
    g_label = f"Grade {'K' if grades_present[0] == 0 else grades_present[0]}" if len(grades_present) == 1 else f"Grades {'K' if grades_present[0] == 0 else grades_present[0]}–{grades_present[-1]}"

    question_bank = _build_question_bank_for_skills(lesson_skills, kid_theme, thoughts, target_count=q_count)
    perf_data = [{"skillId": sid, "accuracyPct": 62 + (idx * 9) % 24, "attempts": 95} for idx, sid in enumerate(lesson_skills[:3])]

    unit_title = str(payload.get("title") or "").strip() or f"{theme['emoji']} {g_label} {domain}: Planner Thought Blueprint"
    return {
        "id": f"unit-thought-{abs(hash(thoughts)) % 100000}",
        "title": unit_title,
        "gradeBand": g_label,
        "standards": standards,
        "plannerThoughts": thoughts,
        "kidTheme": kid_theme,
        "lessons": lessons,
        "skillSequence": full_seq,
        "performanceData": perf_data,
        "questionBank": question_bank,
    }


def _svg_for_html_export(visual_type: str, vp: dict[str, Any]) -> str:
    if visual_type == "fraction_bar":
        total = max(2, int(vp.get("total", 8)))
        shaded = min(total, int(vp.get("shaded", 3)))
        w = 300 / total
        rects = "".join(
            f'<rect x="{10 + i*w:.1f}" y="10" width="{w:.1f}" height="34" fill="{"#3b82f6" if i < shaded else "#f1f5f9"}" stroke="#334155" stroke-width="1.5"/>'
            for i in range(total)
        )
        return f'<svg width="320" height="58" viewBox="0 0 320 58">{rects}</svg>'
    if visual_type == "compensation_jump":
        return (
            '<svg width="320" height="72" viewBox="0 0 320 72">'
            '<line x1="20" y1="48" x2="300" y2="48" stroke="#334155" stroke-width="2"/>'
            '<circle cx="45" cy="48" r="4" fill="#d97706"/><text x="38" y="65" font-size="12">39</text>'
            '<circle cx="115" cy="48" r="4" fill="#059669"/><text x="108" y="65" font-size="12">40</text>'
            '<circle cx="275" cy="48" r="4" fill="#2563eb"/><text x="268" y="65" font-size="12">65</text>'
            '<path d="M45 44 Q80 14 115 44" fill="none" stroke="#d97706" stroke-width="2"/><text x="72" y="20" font-size="11">+1</text>'
            '<path d="M115 44 Q195 8 275 44" fill="none" stroke="#2563eb" stroke-width="2"/><text x="185" y="18" font-size="11">+25</text>'
            "</svg>"
        )
    if visual_type == "triangle":
        lbls = vp.get("labels") or ["A", "B", "C"]
        sides = vp.get("sides") or [4, 5, 7]
        return (
            '<svg width="300" height="86" viewBox="0 0 300 86">'
            '<polygon points="35,68 165,68 100,16" fill="#ede9fe" stroke="#7c3aed" stroke-width="2"/>'
            f'<text x="22" y="74" font-size="12">{html.escape(str(lbls[0]))}</text>'
            f'<text x="170" y="74" font-size="12">{html.escape(str(lbls[1]))}</text>'
            f'<text x="97" y="13" font-size="12">{html.escape(str(lbls[2]))}</text>'
            f'<text x="190" y="40" font-size="11">Sides: {", ".join(str(x) for x in sides)} cm</text>'
            '<text x="190" y="56" font-size="10" fill="#059669">Not drawn to scale</text>'
            "</svg>"
        )
    return (
        '<svg width="300" height="58" viewBox="0 0 300 58">'
        '<rect x="10" y="8" width="280" height="18" fill="#dbeafe" stroke="#2563eb"/>'
        '<rect x="10" y="32" width="165" height="18" fill="#d1fae5" stroke="#059669"/>'
        '<rect x="175" y="32" width="115" height="18" fill="#fef3c7" stroke="#d97706"/>'
        "</svg>"
    )


def render_standalone_html(unit: dict[str, Any], analysis: dict[str, Any]) -> str:
    title = html.escape(str(unit.get("title") or "K-8 Math Planner & Kid Activity Packet"))
    thoughts = html.escape(str(unit.get("plannerThoughts") or "Conceptual CPA unit progression."))
    grade_band = html.escape(str(unit.get("gradeBand") or "Grades K–8"))
    standards = html.escape(", ".join(unit.get("standards") or ["CCSS-M"]))
    lessons = analysis.get("renderedLessons") or []
    qbank = analysis.get("questionBank") or unit.get("questionBank") or []

    lesson_cards = []
    for lsn in lessons:
        svg = _svg_for_html_export(lsn.get("visualType", ""), lsn.get("visualParams", {}))
        tbs = " • ".join(f"{tb['phase']} ({tb['minutes']}m)" for tb in lsn["timeboxes"])
        lesson_cards.append(
            f"""
            <section class="card">
              <div class="meta">Lesson {lsn['lessonIndex']} • Grade {html.escape(lsn['grade'])} • {html.escape(lsn['standardCode'])} • {lsn['durationMinutes']} min • DOK-{html.escape(lsn['dokLevel'])}</div>
              <h2>{html.escape(lsn['title'])}</h2>
              <p><strong>Objective:</strong> {html.escape(lsn['objective'])}</p>
              <p><strong>Pacing:</strong> {html.escape(tbs)}</p>
              <div class="cpa-row">
                <div><strong>Concrete:</strong> {html.escape(lsn['cpa']['concrete'])}</div>
                <div><strong>Pictorial:</strong> {html.escape(lsn['cpa']['pictorial'])}</div>
                <div><strong>Abstract:</strong> {html.escape(lsn['cpa']['abstract'])}</div>
              </div>
              <div class="vis-box">{svg}<div><strong>Kid Activity ({html.escape(lsn['activityType'])}):</strong> {html.escape(lsn['interactiveActivity'])}</div></div>
              <div class="diff-row">
                <div><strong>Tier-2 Remediation:</strong> {html.escape(lsn['remediationBlock'])}</div>
                <div><strong>Tier-3 Enrichment:</strong> {html.escape(lsn['enrichmentBlock'])}</div>
              </div>
            </section>
            """
        )

    q_cards = []
    for qi, q in enumerate(qbank):
        svg = _svg_for_html_export(q.get("visualType", ""), q.get("visualParams", {}))
        opts_html = "".join(
            f'<button class="opt-btn" onclick="checkAns({qi}, \'{html.escape(k)}\', \'{html.escape(q["correctOption"])}\', this)">'
            f'<strong>{html.escape(k)}.</strong> {html.escape(v)}</button>'
            for k, v in (q.get("options") or {}).items()
        )
        fb_json = html.escape(json.dumps(q.get("optionFeedback") or {}))
        q_cards.append(
            f"""
            <section class="card q-card" data-fb="{fb_json}">
              <div class="meta">{html.escape(q.get('kidBadge', f'Question {qi+1}'))} • {html.escape(q.get('standardCode', ''))} • DOK-{q.get('dok', 2)}</div>
              <h3>Q{qi+1}. {html.escape(q['prompt'])}</h3>
              <div class="vis-box">{svg}</div>
              <div class="opts-grid">{opts_html}</div>
              <div class="fb-line" id="fb-{qi}"></div>
            </section>
            """
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{title}</title>
<style>
  body {{ font-family: "Segoe UI", Roboto, Arial, sans-serif; background: #f8fafc; color: #0f172a; margin: 0; padding: 24px; line-height: 1.5; }}
  .wrap {{ max-width: 960px; margin: 0 auto; }}
  header {{ background: linear-gradient(135deg, #2563eb, #7c3aed); color: #fff; padding: 22px 26px; border-radius: 14px; margin-bottom: 18px; display: flex; justify-content: space-between; align-items: center; gap: 16px; }}
  header h1 {{ margin: 0 0 6px; font-size: 22px; }}
  .print-btn {{ background: #fff; color: #1e3a8a; border: 0; border-radius: 8px; padding: 10px 16px; font-weight: 700; cursor: pointer; }}
  .card {{ background: #fff; border: 1px solid #cbd5e1; border-radius: 12px; padding: 18px; margin-bottom: 16px; page-break-inside: avoid; }}
  .meta {{ font-size: 12px; font-weight: 700; color: #2563eb; text-transform: uppercase; margin-bottom: 6px; }}
  .cpa-row, .diff-row {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 10px; margin-top: 10px; background: #f1f5f9; padding: 10px; border-radius: 8px; font-size: 13px; }}
  .vis-box {{ display: flex; flex-wrap: wrap; align-items: center; gap: 16px; margin: 12px 0; padding: 10px; border: 1px dashed #94a3b8; border-radius: 8px; background: #fff; }}
  .opts-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-top: 10px; }}
  .opt-btn {{ text-align: left; padding: 10px 12px; border: 2px solid #cbd5e1; border-radius: 8px; background: #f8fafc; cursor: pointer; font-size: 14px; }}
  .opt-btn.right {{ border-color: #10b981; background: #d1fae5; }}
  .opt-btn.wrong {{ border-color: #ef4444; background: #fee2e2; }}
  .fb-line {{ margin-top: 8px; font-size: 13px; font-weight: 600; }}
  @media print {{ body {{ background: #fff; padding: 0; }} .print-btn {{ display: none; }} }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>{title}</h1>
      <div>{grade_band} • Standards: {standards} • LXD Score: {analysis.get('lxdScore', 90)}/100</div>
      <div style="font-size:13px; opacity:0.92; margin-top:4px;"><strong>Planner Vision:</strong> {thoughts}</div>
    </div>
    <button class="print-btn" onclick="window.print()">Print / Save PDF</button>
  </header>
  <h2>Part 1 — Visual Lesson Blueprints</h2>
  {''.join(lesson_cards)}
  <h2>Part 2 — Kid-Friendly Interactive Question Bank</h2>
  {''.join(q_cards)}
</div>
<script>
function checkAns(idx, chosen, correct, btn) {{
  const card = btn.closest('.q-card');
  const fbMap = JSON.parse(card.getAttribute('data-fb') || '{{}}');
  card.querySelectorAll('.opt-btn').forEach(b => b.classList.remove('right', 'wrong'));
  btn.classList.add(chosen === correct ? 'right' : 'wrong');
  const out = document.getElementById('fb-' + idx);
  out.style.color = chosen === correct ? '#047857' : '#b91c1c';
  out.textContent = fbMap[chosen] || (chosen === correct ? 'Great job!' : 'Try checking the visual model!');
}}
</script>
</body>
</html>"""
