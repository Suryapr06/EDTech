"""Tool 2: Content Studio & OCI Object Storage Vault (Generate, Classify/Segregate, Version, Promote Master)."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Any

from edtech_core.db_adapter import SuiteDataStore
from edtech_core.oci_genai import extract_json_object, invoke_chat_completion, resolve_ai_mode
from edtech_core.oci_storage import RESERVED_SUBDIRS, SEGREGATED_FOLDERS, StudioVaultStorage, utc_now
from edtech_core.orchestrator_engine import MasterOrchestrator


def slugify(text: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return cleaned or "curriculum-unit"


def generate_local_package(params: dict[str, Any]) -> dict[str, Any]:
    title = str(params.get("title") or "Future-Ready Learning Unit").strip()
    subject = str(params.get("subject") or "STEM & Digital Literacy").strip()
    grade = str(params.get("gradeLevel") or "Grade 8 (Ages 13-14)").strip()
    horizon = int(params.get("targetHorizonYears") or 3)
    notes = str(params.get("customNotes") or "").strip()

    raw_standards = params.get("standards") or []
    if isinstance(raw_standards, str):
        standards = [s.strip() for s in raw_standards.splitlines() if s.strip()]
    else:
        standards = [str(s).strip() for s in raw_standards if str(s).strip()]
    if not standards:
        standards = [
            f"{subject[:4].upper()}-STD-1: Analyze core concepts, evidence, and transfer applications",
            f"ISTE-1.3: Evaluate accuracy, bias, and critical reasoning in {subject} contexts",
        ]

    notes_block = f"\n\nAuthor Focus Notes: {notes}" if notes else ""

    lesson_plan = (
        f"# Lesson Plan: {title}\n"
        f"- **Subject:** {subject}\n"
        f"- **Grade Level:** {grade}\n"
        f"- **Future-Readiness Horizon:** {horizon} years\n"
        f"- **Aligned Standards:** {'; '.join(standards)}\n\n"
        f"## Learning Objective\n"
        f"Students investigate core principles of **{title}**, calculate and verify evidence from structured examples, "
        f"and apply critical thinking plus AI-assisted inquiry checkpoints to solve a transferable real-world scenario.\n\n"
        f"## Pacing & Instructional Flow (60 Minutes)\n"
        f"1. **Hook (10 min):** Collaborative warm-up prompt connecting {title} to a real student context.\n"
        f"2. **Guided Inquiry (20 min):** Small-group investigation with worked examples, subgroup comparisons, and structured discourse.\n"
        f"3. **Collaborative Build & AI-Assisted Verification (20 min):** Learners draft a solution artifact and critique an AI-assisted hint for accuracy and bias.\n"
        f"4. **Closure & Exit Ticket (10 min):** Transfer scenario requiring independent justification.{notes_block}"
    )

    teacher_guide = (
        f"# Teacher Guide & Script: {title}\n\n"
        f"## Facilitation Script & Pacing\n"
        f"Use think-pair-share during the 10-minute hook before introducing formal {subject} terminology. "
        f"Pause at minute 25 for a whole-class formative check.\n\n"
        f"## Differentiation & Scaffolding\n"
        f"- **Intervention Support:** Provide sentence frames, pre-labeled worked examples, and step-by-step calculation scaffolds.\n"
        f"- **Accessibility:** Offer oral response options, dyslexia-friendly spacing, and alt-text tables.\n"
        f"- **Extension / Enrichment:** Challenge fast finishers to design a multi-variable rubric and test edge-case assumptions.\n\n"
        f"## Misconception Alert\n"
        f"Clarify common conceptual traps early rather than relying on rote memorization; ask students to justify why each step holds."
    )

    practice_items = (
        f"# Practice Items: {title}\n\n"
        f"1. **Foundational Analysis:** Given a sample dataset or scenario on {title}, calculate the primary ratio/percentage and identify key evidence.\n"
        f"2. **Critique & AI Literacy Check:** Review a sample AI-generated explanation for {title} that omits source citations; rewrite the prompt to enforce verification and primary evidence.\n"
        f"3. **Transfer Task:** Design 3 measurable criteria to evaluate a real-world {subject} system related to {title} over the next {horizon} years."
    )

    assessment = (
        f"# Formative & Summative Assessment: {title}\n\n"
        f"- **Part A — Exit Ticket (10 pts):** Short analytical problem verifying conceptual understanding and calculation accuracy.\n"
        f"- **Part B — Peer Audit & Transfer Rubric (20 pts):** Evaluates evidence quality, subgroup/edge-case reasoning, and transferability.\n"
        f"- **Accessibility Accommodations:** Dyslexia-friendly 11pt typography, 1.5x line spacing, alt-text diagrams, and oral/typed submission parity."
    )

    answer_key = (
        f"# Verified Answer Key & Scoring Rubric: {title}\n\n"
        f"- **Item 1 Solution:** Full credit requires accurate calculation steps, clear percentage/ratio units, and cited evidence from the sample table.\n"
        f"- **Item 2 Solution:** Valid prompt rewrite specifies target audience ({grade}), source-verification constraint, and explicit uncertainty check.\n"
        f"- **Item 3 Rubric (Transfer):** 3/3 criteria must be measurable, reference stakeholder impact, and include a human-in-the-loop review step."
    )

    design_recommendations = (
        f"# Design & UX Recommendations: {title}\n\n"
        f"- **Visual Palette:** Colorblind-safe Okabe-Ito palette with WCAG 2.1 AA contrast (>= 4.5:1).\n"
        f"- **Cognitive Load:** Limit slide/card density to <= 35 words per card using progressive disclosure.\n"
        f"- **Print & Digital Consistency:** Maintain 1.5x line height, consistent H1-H3 hierarchy, and explicit boxed answer areas."
    )

    pdf_spec = (
        f"Exported 6-page Student Workbook & Teacher Guide PDF for '{title}'. "
        f"11pt sans-serif typography, 0.75in margins, explicit 4-line boxed answer space per practice item, "
        f"tagged headings (H1-H3) for screen reader accessibility, and 300 DPI print readiness verified."
    )

    image_spec = (
        f"3 high-contrast vector SVG/PNG diagrams for '{title}': "
        f"(1) Labeled conceptual progression chart with descriptive alt-text; "
        f"(2) Diverse, inclusive {grade} learner collaboration illustration; "
        f"(3) Step-by-step inquiry & verification flowchart numbered 1-4."
    )

    figma_spec = (
        f"Figma prototype '{slugify(title)}-interactive-v1': 12-column responsive grid, clear information hierarchy "
        f"(H1 28px / Body 16px), interactive student journey stepper (Hook -> Inquiry -> Build -> Reflect), "
        f"keyboard tab order annotated, WCAG AA contrast tokens verified."
    )

    return {
        "title": title,
        "subject": subject,
        "gradeLevel": grade,
        "standards": standards,
        "targetHorizonYears": horizon,
        "content": {
            "lessonPlan": lesson_plan,
            "teacherGuide": teacher_guide,
            "practiceItems": practice_items,
            "assessment": assessment,
            "answerKey": answer_key,
            "designRecommendations": design_recommendations,
        },
        "assets": {
            "pdf": pdf_spec,
            "images": image_spec,
            "figma": figma_spec,
        },
    }


def generate_ai_package(params: dict[str, Any], mode: str, llm_config: dict[str, Any] | None = None) -> dict[str, Any]:
    effective = resolve_ai_mode(mode, llm_config)
    if effective == "local":
        return generate_local_package(params)

    system_prompt = (
        "You are an expert Future-Ready Curriculum Designer (Planner Architect). Return ONLY a valid JSON object with keys: "
        '"title", "subject", "gradeLevel", "standards" (list of strings), "targetHorizonYears" (int), '
        '"content": {"lessonPlan", "teacherGuide", "practiceItems", "assessment", "answerKey", "designRecommendations"}, '
        '"assets": {"pdf", "images", "figma"}. '
        "Include timeboxed pacing, differentiation/intervention scaffolds, misconception alerts, WCAG accessibility, "
        "11pt+ tagged PDF spec, high-contrast labeled image spec with alt-text, and Figma tab-order/contrast spec."
    )
    user_prompt = json.dumps(params, indent=2)
    raw = invoke_chat_completion(system_prompt, user_prompt, mode=effective, llm_config=llm_config, temperature=0.3)
    return extract_json_object(raw)


def classify_file(file_path: Path) -> tuple[str, str]:
    name = file_path.name.lower()
    ext = file_path.suffix.lower()
    snippet = ""
    if ext in {".md", ".txt", ".json", ".csv", ".html", ".htm"}:
        try:
            snippet = file_path.read_text(encoding="utf-8", errors="ignore")[:1500].lower()
        except OSError:
            snippet = ""
    combined = f"{name}\n{snippet}"

    if ext in {".png", ".jpg", ".jpeg", ".svg", ".webp", ".gif", ".pdf"}:
        return "07_media_and_pdf_specs", f"Matched media/document extension '{ext}'"
    if ext in {".fig"}:
        return "06_design_and_ux", "Matched Figma design extension '.fig'"

    rules = [
        ("05_answer_keys", ["answer key", "answer_key", "answerkey", "solutions", "scoring rubric"], "Matched answer key / solution keywords"),
        ("04_assessments", ["assessment", "quiz", "exam", "exit ticket", "summative", "formative"], "Matched assessment keywords"),
        ("03_practice_items", ["practice", "worksheet", "exercise", "homework", "drill"], "Matched practice item keywords"),
        ("02_teacher_guides", ["teacher guide", "teacher_guide", "facilitat", "misconception", "script", "differentiation"], "Matched teacher guide keywords"),
        ("08_agent_reviews_and_audit", ["audit", "review", "orchestrator", "escalation", "confidence", "qa_"], "Matched review/audit keywords"),
        ("06_design_and_ux", ["figma", "ux", "wireframe", "ui", "design recommendation", "hierarchy"], "Matched design/UX keywords"),
        ("07_media_and_pdf_specs", ["pdf", "print", "diagram", "alt-text", "alt text", "illustration", "image"], "Matched media/PDF spec keywords"),
        ("01_lesson_plans", ["lesson", "objective", "pacing", "curriculum", "unit", "syllabus"], "Matched lesson plan keywords"),
    ]
    for folder, keywords, reason in rules:
        if any(kw in name for kw in keywords):
            return folder, f"{reason} (filename)"
    for folder, keywords, reason in rules:
        if any(kw in combined for kw in keywords):
            return folder, f"{reason} (content)"
    return "01_lesson_plans", "Default curriculum text fallback"


class ContentStudioService:
    """Manages content generation, 8-folder segregation, versioning, master promotion, and 14-agent gating."""

    def __init__(self, store: SuiteDataStore, vault: StudioVaultStorage) -> None:
        self.store = store
        self.vault = vault

    def preview_segregation(self, root_dir: str | Path | None = None, source_dir: str | Path | None = None) -> list[dict[str, Any]]:
        root = self.vault.ensure_layout(root_dir)
        candidates: list[Path] = []
        if source_dir:
            src = Path(source_dir).expanduser().resolve()
            if not src.is_dir():
                raise ValueError(f"Source folder does not exist: {src}")
            for item in sorted(src.iterdir()):
                if item.is_file() and not item.name.startswith("."):
                    candidates.append(item)
        else:
            for item in sorted((root / "_inbox").iterdir()):
                if item.is_file() and not item.name.startswith("."):
                    candidates.append(item)
            for item in sorted(root.iterdir()):
                if item.is_file() and not item.name.startswith("."):
                    candidates.append(item)

        plan = []
        for f in candidates:
            folder, reason = classify_file(f)
            plan.append(
                {
                    "fileName": f.name,
                    "sourcePath": str(f),
                    "targetFolder": folder,
                    "targetLabel": SEGREGATED_FOLDERS[folder]["label"],
                    "reason": reason,
                    "sizeBytes": f.stat().st_size,
                }
            )
        return plan

    def run_segregation(
        self,
        root_dir: str | Path | None = None,
        source_dir: str | Path | None = None,
        *,
        move_files: bool = False,
    ) -> dict[str, Any]:
        root = self.vault.ensure_layout(root_dir)
        plan = self.preview_segregation(root, source_dir)
        index = self.vault.load_index(root)
        moved = []

        for item in plan:
            src = Path(item["sourcePath"])
            dest_dir = root / item["targetFolder"]
            dest = dest_dir / src.name
            if dest.exists():
                dest = dest_dir / f"{src.stem}_{utc_now().replace(':', '')}{src.suffix}"
            raw = src.read_bytes()
            rel = str(dest.relative_to(root)).replace("\\", "/")
            meta = self.vault.put_object(root, rel, raw)
            if move_files:
                src.unlink()
            moved.append({**item, "destRelativePath": rel, **meta})

        index["segregationHistory"].append({"timestamp": utc_now(), "count": len(moved), "mode": "move" if move_files else "copy", "items": moved})
        self.vault.save_index(root, index)
        return {"segregatedCount": len(moved), "items": moved, "workspace": self.get_workspace_summary(root)}

    def run_gate_on_bundle(self, bundle: dict[str, Any], *, mode: str = "local", llm_config: dict[str, Any] | None = None) -> dict[str, Any]:
        orch = MasterOrchestrator(self.store)
        pkg = self.store.create_package(
            {
                "title": bundle["title"],
                "subject": bundle["subject"],
                "gradeLevel": bundle["gradeLevel"],
                "standards": bundle["standards"],
                "targetHorizonYears": bundle.get("targetHorizonYears", 3),
                "content": bundle["content"],
                "assets": bundle["assets"],
            },
            actor="contentStudio",
        )
        snapshot = orch.run_pipeline(pkg["id"], mode=mode, llm_config=llm_config)
        return snapshot

    def promote_version_to_master(self, version_num: int, root_dir: str | Path | None = None) -> dict[str, Any]:
        root = self.vault.ensure_layout(root_dir)
        index = self.vault.load_index(root)
        entry = next((v for v in index["versions"] if v["version"] == version_num), None)
        if not entry:
            raise ValueError(f"Version v{version_num} not found.")
        version_dir = root / "versions" / f"v{version_num}"
        if not version_dir.is_dir():
            raise ValueError(f"Version folder '{version_dir}' is missing on disk.")

        master_dir = root / "master"
        self.vault.clear_dir_files(master_dir)

        copied_files = []
        for src in sorted(version_dir.rglob("*")):
            if src.is_file():
                rel_inside = src.relative_to(version_dir)
                dest_rel = (Path("master") / rel_inside).as_posix()
                meta = self.vault.put_object(root, dest_rel, src.read_bytes())
                copied_files.append(meta)

        manifest = {
            "promotedAt": utc_now(),
            "masterVersion": version_num,
            "packageTitle": entry["title"],
            "slug": entry["slug"],
            "gateDecision": entry.get("gateSummary", {}).get("finalDecision"),
            "fileCount": len(copied_files),
            "files": copied_files,
        }
        self.vault.put_object(root, "master/MASTER_MANIFEST.json", json.dumps(manifest, indent=2) + "\n")
        index["masterVersion"] = version_num
        self.vault.save_index(root, index)
        return manifest

    def generate_and_segregate(
        self,
        params: dict[str, Any],
        *,
        root_dir: str | Path | None = None,
        mode: str = "local",
        llm_config: dict[str, Any] | None = None,
        run_quality_gate: bool = True,
        promote_to_master: bool = True,
    ) -> dict[str, Any]:
        root = self.vault.ensure_layout(root_dir)
        bundle = generate_ai_package(params, mode, llm_config)
        return self.publish_bundle_to_studio(
            bundle,
            root_dir=root,
            mode=mode,
            llm_config=llm_config,
            run_quality_gate=run_quality_gate,
            promote_to_master=promote_to_master,
        )

    def publish_bundle_to_studio(
        self,
        bundle: dict[str, Any],
        *,
        root_dir: str | Path | None = None,
        mode: str = "local",
        llm_config: dict[str, Any] | None = None,
        run_quality_gate: bool = True,
        promote_to_master: bool = True,
        extra_files: dict[str, tuple[str, str]] | None = None,
    ) -> dict[str, Any]:
        root = self.vault.ensure_layout(root_dir)
        index = self.vault.load_index(root)
        version_num = len(index["versions"]) + 1
        slug = slugify(bundle["title"])
        tag = f"{slug}_v{version_num}"
        c = bundle["content"]
        a = bundle["assets"]

        gate_snapshot = self.run_gate_on_bundle(bundle, mode=mode, llm_config=llm_config) if run_quality_gate else None
        gate_summary = (
            {
                "packageId": gate_snapshot["package"]["id"],
                "workflowStatus": gate_snapshot["package"]["workflowStatus"],
                "finalDecision": gate_snapshot["package"]["finalDecision"],
                "reviewCount": len(gate_snapshot["currentCycleReviews"]),
                "stagesPassed": sum(1 for s in gate_snapshot["stages"] if s["gate"]["passed"]),
            }
            if gate_snapshot
            else {"workflowStatus": "Gate Skipped", "finalDecision": None}
        )

        review_md_lines = [
            f"# 14-Agent Quality Gate Summary: {bundle['title']} (v{version_num})",
            f"- **Workflow Status:** {gate_summary.get('workflowStatus')}",
            f"- **Final Decision:** {gate_summary.get('finalDecision') or 'Pending'}",
            f"- **Timestamp:** {utc_now()}\n",
        ]
        if gate_snapshot:
            for r in gate_snapshot["currentCycleReviews"]:
                review_md_lines.append(f"## {r['agentId']} ({r['agentRole']}) — {r['status']} ({r['confidenceScore']}%)")
                review_md_lines.append(f"- **Next Action:** {r['nextAction']}")
                if r["criticalIssues"]:
                    review_md_lines.append(f"- **Critical:** {'; '.join(r['criticalIssues'])}")
                if r["majorIssues"]:
                    review_md_lines.append(f"- **Major:** {'; '.join(r['majorIssues'])}")
                review_md_lines.append("")

        artifacts: list[tuple[str, str, str]] = [
            ("01_lesson_plans", f"{tag}_lesson_plan.md", c["lessonPlan"]),
            ("02_teacher_guides", f"{tag}_teacher_guide.md", c["teacherGuide"]),
            ("03_practice_items", f"{tag}_practice_items.md", c["practiceItems"]),
            ("04_assessments", f"{tag}_assessment.md", c["assessment"]),
            ("05_answer_keys", f"{tag}_answer_key.md", c["answerKey"]),
            ("06_design_and_ux", f"{tag}_design_ux.md", f"{c['designRecommendations']}\n\n## Figma Spec\n{a['figma']}"),
            ("07_media_and_pdf_specs", f"{tag}_media_pdf.md", f"# PDF Export Spec\n{a['pdf']}\n\n# Image Spec\n{a['images']}"),
            ("08_agent_reviews_and_audit", f"{tag}_gate_report.md", "\n".join(review_md_lines)),
            ("08_agent_reviews_and_audit", f"{tag}_bundle.json", json.dumps({"bundle": bundle, "gate": gate_snapshot}, indent=2)),
        ]
        if extra_files:
            for fname, (folder, fcontent) in extra_files.items():
                artifacts.append((folder, fname, fcontent))

        written = []
        for folder, fname, text in artifacts:
            written.append(self.vault.put_object(root, f"{folder}/{fname}", text))
            written.append(self.vault.put_object(root, f"versions/v{version_num}/{folder}/{fname}", text))

        master_doc = (
            f"# MASTER FINAL CURRICULUM PACKAGE (v{version_num}): {bundle['title']}\n\n"
            f"- **Subject:** {bundle['subject']} | **Grade:** {bundle['gradeLevel']}\n"
            f"- **Standards:** {', '.join(bundle['standards'])}\n"
            f"- **Gate Decision:** {gate_summary.get('finalDecision') or 'Unreviewed'}\n\n"
            f"---\n\n{c['lessonPlan']}\n\n---\n\n{c['teacherGuide']}\n\n---\n\n{c['practiceItems']}\n\n"
            f"---\n\n{c['assessment']}\n\n---\n\n{c['answerKey']}\n\n---\n\n{c['designRecommendations']}\n"
        )
        self.vault.put_object(root, f"versions/v{version_num}/MASTER_CURRICULUM_PACKAGE.md", master_doc)

        version_entry = {
            "version": version_num,
            "createdAt": utc_now(),
            "title": bundle["title"],
            "slug": slug,
            "mode": mode,
            "gateSummary": gate_summary,
            "fileCount": len(artifacts) + 1,
        }
        index["versions"].append(version_entry)
        self.vault.save_index(root, index)

        master_manifest = self.promote_version_to_master(version_num, root) if promote_to_master else None
        return {
            "version": version_entry,
            "gateSnapshot": gate_snapshot,
            "masterManifest": master_manifest,
            "workspace": self.get_workspace_summary(root),
        }

    def get_workspace_summary(self, root_dir: str | Path | None = None) -> dict[str, Any]:
        root = self.vault.ensure_layout(root_dir)
        index = self.vault.load_index(root)

        folders = []
        for key, meta in SEGREGATED_FOLDERS.items():
            fdir = root / key
            files = [
                {
                    "name": p.name,
                    "relativePath": str(p.relative_to(root)).replace("\\", "/"),
                    "sizeBytes": p.stat().st_size,
                }
                for p in sorted(fdir.iterdir())
                if p.is_file()
            ]
            folders.append({"id": key, **meta, "fileCount": len(files), "files": files})

        master_files = [
            {
                "name": p.name,
                "relativePath": str(p.relative_to(root)).replace("\\", "/"),
                "sizeBytes": p.stat().st_size,
            }
            for p in sorted((root / "master").rglob("*"))
            if p.is_file()
        ]
        inbox_files = [
            {
                "name": p.name,
                "relativePath": str(p.relative_to(root)).replace("\\", "/"),
                "sizeBytes": p.stat().st_size,
            }
            for p in sorted((root / "_inbox").iterdir())
            if p.is_file() and not p.name.startswith(".")
        ]

        return {
            "rootPath": str(root),
            "ociBucket": self.vault.oci_bucket or "local-mirror",
            "ociEnabled": self.vault.oci_enabled,
            "masterVersion": index.get("masterVersion"),
            "versions": list(reversed(index.get("versions", []))),
            "folders": folders,
            "masterFiles": master_files,
            "inboxFiles": inbox_files,
        }

    def read_workspace_file(self, rel_path: str, root_dir: str | Path | None = None) -> dict[str, Any]:
        root = self.vault.ensure_layout(root_dir)
        target = (root / rel_path).resolve()
        if not str(target).startswith(str(root.resolve())) or not target.is_file():
            raise ValueError("File not found inside workspace.")
        return {"relativePath": rel_path.replace("\\", "/"), "content": target.read_text(encoding="utf-8", errors="replace")}

    def write_workspace_file(self, rel_path: str, content: str, root_dir: str | Path | None = None) -> dict[str, Any]:
        root = self.vault.ensure_layout(root_dir)
        return self.vault.put_object(root, rel_path, content)
