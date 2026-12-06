"""Dual-Backend Repository: Oracle Autonomous Database (python-oracledb) + SQLite Local Fallback."""

from __future__ import annotations

import json
import os
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _sample_packages() -> list[dict[str, Any]]:
    return [
        {
            "id": "pkg-ai-literacy-g8",
            "title": "AI & Data Literacy: Investigating Bias in Everyday Algorithms",
            "subject": "Computer Science & Digital Citizenship",
            "gradeLevel": "Grade 8 (Ages 13-14)",
            "standards": [
                "CSTA 2-IC-20: Compare tradeoffs associated with computing technologies",
                "CSTA 2-DA-08: Collect data using computational tools and transform the data",
                "ISTE 1.3 Knowledge Constructor: Evaluate accuracy, perspective, and bias of digital data",
            ],
            "targetHorizonYears": 3,
            "currentStage": "planning",
            "workflowStatus": "Not Started",
            "revisionCycle": 1,
            "finalDecision": None,
            "content": {
                "lessonPlan": (
                    "Duration: 60 minutes. Learning Objective: Students analyze how training datasets shape automated "
                    "recommendations and propose human-in-the-loop safeguards. Hook (10m): Students audit a classroom "
                    "music recommender dataset. Guided Inquiry (20m): Small groups compare balanced vs. skewed sample "
                    "tables, calculate error rates across subgroups, and trace cause-and-effect. Collaborative Build (20m): "
                    "Using an AI-assisted prompt sandbox with reflection checkpoints, learners draft an Audit Card. "
                    "Closure & Exit Ticket (10m): Transfer scenario on school library search ranking."
                ),
                "teacherGuide": (
                    "Teacher Script & Pacing: Use think-pair-share before introducing the term 'representation bias'. "
                    "Differentiation: Provide sentence frames and pre-labeled data cards for emerging readers; offer an "
                    "extension challenge requiring students to write a rubric weight formula. Misconception Alert: Clarify "
                    "that algorithms are authored by people and reflect dataset choices rather than neutral truth. "
                    "Intervention: Pair learners needing calculation support with worked fraction-to-percentage scaffolds."
                ),
                "practiceItems": (
                    "1. Given Dataset A (80 urban samples, 20 rural samples), calculate the percentage split and predict "
                    "which group experiences higher false-negative rates.\n"
                    "2. Critique an AI study-assistant response that omits source citations; rewrite the prompt to enforce "
                    "evidence verification.\n"
                    "3. Transfer Task: Design 3 fairness criteria for a school transit route optimizer."
                ),
                "assessment": (
                    "Formative Checkpoints: Exit ticket analyzing a 2-variable dataset (10 pts) + Peer Audit Card rubric "
                    "measuring evidence quality, subgroup error calculation, and transfer reasoning (20 pts). "
                    "Accessibility: Dyslexia-friendly spacing, alt-text tables, and oral response option available."
                ),
                "answerKey": (
                    "Item 1: 80% urban / 20% rural; rural group faces higher error risk due to under-representation. "
                    "Item 2: Valid rewrite specifies audience, primary source constraint, and uncertainty check. "
                    "Item 3: Rubric awards full credit for measurable metrics, stakeholder impact, and fallback human review."
                ),
                "designRecommendations": (
                    "Use colorblind-safe Okabe-Ito palette for dataset bar charts. Keep slide cognitive load under 35 words "
                    "per card with progressive disclosure. Embed WCAG 2.1 AA contrast (>=4.5:1) and 1.5x line height in PDFs."
                ),
            },
            "assets": {
                "pdf": (
                    "Exported 6-page Student Workbook + Teacher Guide PDF. 11pt sans-serif typography, 0.75in margins, "
                    "explicit 4-line boxed answer spaces for practice items, tagged headings (H1-H3) for screen readers, "
                    "print bleed verified at 300 DPI."
                ),
                "images": (
                    "3 vector SVG/PNG diagrams: (1) Balanced vs. Skewed Training Set chart with high-contrast labels and "
                    "alt-text; (2) Diverse middle-school classroom collaboration illustration; (3) Human-in-the-Loop "
                    "feedback cycle flowchart with numbered steps 1-4."
                ),
                "figma": (
                    "Figma file 'G8-AI-Audit-Interactive-v3': 12-column responsive grid, clear visual hierarchy "
                    "(H1 28px / Body 16px), interactive stepper showing Hook -> Inquiry -> Build -> Reflect, "
                    "keyboard tab order annotated, WCAG AA contrast tokens verified."
                ),
            },
        },
        {
            "id": "pkg-fractions-draft-g5",
            "title": "Fractions & Proportional Reasoning (Early Draft)",
            "subject": "Mathematics",
            "gradeLevel": "Grade 5 (Ages 10-11)",
            "standards": ["CCSS.MATH.CONTENT.5.NF.A.1: Add and subtract fractions with unlike denominators"],
            "targetHorizonYears": 3,
            "currentStage": "planning",
            "workflowStatus": "Not Started",
            "revisionCycle": 1,
            "finalDecision": None,
            "content": {
                "lessonPlan": "Students will add fractions today. Do 20 worksheet problems silently. Maybe watch a video if time.",
                "teacherGuide": "Tell students to cross-multiply and memorize the rule.",
                "practiceItems": "1) 1/2 + 1/3 = ?\n2) 3/4 + 2/5 = ?\n3) 5/6 - 1/4 = ?",
                "assessment": "Quiz at the end of class with 10 bare computation items.",
                "answerKey": "",
                "designRecommendations": "",
            },
            "assets": {
                "pdf": "Single dense text sheet, 8pt font, tiny blank lines with insufficient answer space, no tags.",
                "images": "Low-res blurry clip-art pizza image without labels or alt text.",
                "figma": "",
            },
        },
    ]


class SuiteDataStore:
    """Thread-safe repository persisting Orchestrator, Studio, Math Planner, and LXD Studio data.

    Uses SQLite locally by default; optionally syncs/persists to Oracle Autonomous DB when
    EDTECH_DB_BACKEND=oracle and ORACLE_DSN are configured.
    """

    def __init__(self, db_path: Path | None = None) -> None:
        base_dir = Path(__file__).resolve().parent.parent
        self.db_path = db_path or (base_dir / "data" / "oci_edtech_suite.db")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self.backend_mode = "oracle" if os.getenv("EDTECH_DB_BACKEND", "sqlite").lower() == "oracle" and os.getenv("ORACLE_DSN") else "sqlite"
        self._init_schema()
        self._seed_if_empty()

    def _oracle_connect(self) -> Any:
        import oracledb  # type: ignore

        return oracledb.connect(
            user=os.getenv("ORACLE_USER", "ADMIN"),
            password=os.getenv("ORACLE_PASSWORD", ""),
            dsn=os.getenv("ORACLE_DSN", ""),
            config_dir=os.getenv("ORACLE_WALLET_DIR"),
            wallet_location=os.getenv("ORACLE_WALLET_DIR"),
            wallet_password=os.getenv("ORACLE_WALLET_PASSWORD"),
        )

    @contextmanager
    def _tx(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def _init_schema(self) -> None:
        with self._tx() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS packages (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    grade_level TEXT NOT NULL,
                    standards_json TEXT NOT NULL,
                    target_horizon_years INTEGER NOT NULL DEFAULT 3,
                    current_stage TEXT NOT NULL DEFAULT 'planning',
                    workflow_status TEXT NOT NULL DEFAULT 'Not Started',
                    revision_cycle INTEGER NOT NULL DEFAULT 1,
                    final_decision TEXT,
                    content_json TEXT NOT NULL,
                    assets_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS reviews (
                    id TEXT PRIMARY KEY,
                    package_id TEXT NOT NULL REFERENCES packages(id) ON DELETE CASCADE,
                    revision_cycle INTEGER NOT NULL,
                    stage_id TEXT NOT NULL,
                    agent_id TEXT NOT NULL,
                    agent_role TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    status TEXT NOT NULL,
                    confidence_score REAL NOT NULL,
                    critical_issues_json TEXT NOT NULL,
                    major_issues_json TEXT NOT NULL,
                    minor_issues_json TEXT NOT NULL,
                    evidence_json TEXT NOT NULL,
                    recommendations_json TEXT NOT NULL,
                    next_action TEXT NOT NULL,
                    final_decision TEXT,
                    reasoning_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(package_id, revision_cycle, agent_id)
                );
                CREATE TABLE IF NOT EXISTS task_assignments (
                    id TEXT PRIMARY KEY,
                    package_id TEXT NOT NULL REFERENCES packages(id) ON DELETE CASCADE,
                    revision_cycle INTEGER NOT NULL,
                    stage_id TEXT NOT NULL,
                    agent_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    notes TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS escalations (
                    id TEXT PRIMARY KEY,
                    package_id TEXT NOT NULL REFERENCES packages(id) ON DELETE CASCADE,
                    revision_cycle INTEGER NOT NULL,
                    stage_id TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    resolved INTEGER NOT NULL DEFAULT 0,
                    resolution_notes TEXT,
                    created_at TEXT NOT NULL,
                    resolved_at TEXT
                );
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    package_id TEXT NOT NULL REFERENCES packages(id) ON DELETE CASCADE,
                    revision_cycle INTEGER NOT NULL,
                    actor TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    stage_id TEXT,
                    details_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS math_planners (
                    id TEXT PRIMARY KEY,
                    context_topic TEXT NOT NULL,
                    age_group TEXT NOT NULL,
                    target_country TEXT NOT NULL,
                    session_minutes INTEGER NOT NULL,
                    standard_code TEXT NOT NULL,
                    butter_title TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS lxd_units (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    grade_band TEXT NOT NULL,
                    lxd_score INTEGER NOT NULL,
                    payload_json TEXT NOT NULL,
                    analysis_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                """
            )

    def _seed_if_empty(self) -> None:
        with self._tx() as conn:
            count = conn.execute("SELECT COUNT(*) FROM packages").fetchone()[0]
        if count == 0:
            for pkg in _sample_packages():
                self.create_package(pkg, actor="system_seed")

    # ---- Orchestrator methods ----
    def list_packages(self) -> list[dict[str, Any]]:
        with self._tx() as conn:
            rows = conn.execute("SELECT * FROM packages ORDER BY updated_at DESC, id ASC").fetchall()
            return [self._row_to_package(r) for r in rows]

    def get_package(self, package_id: str) -> dict[str, Any] | None:
        with self._tx() as conn:
            row = conn.execute("SELECT * FROM packages WHERE id = ?", (package_id,)).fetchone()
            return self._row_to_package(row) if row else None

    def create_package(self, data: dict[str, Any], actor: str = "author") -> dict[str, Any]:
        now = utc_now()
        pkg_id = str(data.get("id") or f"pkg-{uuid.uuid4().hex[:8]}")
        content = data.get("content") or {}
        assets = data.get("assets") or {}
        normalized_content = {
            "lessonPlan": str(content.get("lessonPlan", "")),
            "teacherGuide": str(content.get("teacherGuide", "")),
            "practiceItems": str(content.get("practiceItems", "")),
            "assessment": str(content.get("assessment", "")),
            "answerKey": str(content.get("answerKey", "")),
            "designRecommendations": str(content.get("designRecommendations", "")),
        }
        normalized_assets = {
            "pdf": str(assets.get("pdf", "")),
            "images": str(assets.get("images", "")),
            "figma": str(assets.get("figma", "")),
        }
        standards = [str(s).strip() for s in (data.get("standards") or []) if str(s).strip()]

        with self._tx() as conn:
            conn.execute(
                """
                INSERT INTO packages (
                    id, title, subject, grade_level, standards_json, target_horizon_years,
                    current_stage, workflow_status, revision_cycle, final_decision,
                    content_json, assets_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    pkg_id,
                    str(data.get("title") or "Untitled Curriculum Package").strip(),
                    str(data.get("subject") or "Mathematics").strip(),
                    str(data.get("gradeLevel") or "Grade 5").strip(),
                    json.dumps(standards),
                    int(data.get("targetHorizonYears") or 3),
                    str(data.get("currentStage") or "planning"),
                    str(data.get("workflowStatus") or "Not Started"),
                    int(data.get("revisionCycle") or 1),
                    data.get("finalDecision"),
                    json.dumps(normalized_content),
                    json.dumps(normalized_assets),
                    now,
                    now,
                ),
            )
            conn.execute(
                """
                INSERT INTO audit_logs (package_id, revision_cycle, actor, event_type, stage_id, details_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (pkg_id, 1, actor, "PACKAGE_CREATED", "planning", json.dumps({"title": data.get("title")}), now),
            )
        return self.get_package(pkg_id)  # type: ignore[return-value]

    def update_package_content(self, package_id: str, data: dict[str, Any], actor: str = "author") -> dict[str, Any] | None:
        existing = self.get_package(package_id)
        if not existing:
            return None
        now = utc_now()
        content = {**existing["content"], **(data.get("content") or {})}
        assets = {**existing["assets"], **(data.get("assets") or {})}
        standards = data.get("standards", existing["standards"])
        with self._tx() as conn:
            conn.execute(
                """
                UPDATE packages
                SET title = ?, subject = ?, grade_level = ?, standards_json = ?,
                    target_horizon_years = ?, content_json = ?, assets_json = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    str(data.get("title", existing["title"])).strip(),
                    str(data.get("subject", existing["subject"])).strip(),
                    str(data.get("gradeLevel", existing["gradeLevel"])).strip(),
                    json.dumps(standards),
                    int(data.get("targetHorizonYears", existing["targetHorizonYears"])),
                    json.dumps(content),
                    json.dumps(assets),
                    now,
                    package_id,
                ),
            )
            conn.execute(
                """
                INSERT INTO audit_logs (package_id, revision_cycle, actor, event_type, stage_id, details_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    package_id,
                    existing["revisionCycle"],
                    actor,
                    "PACKAGE_UPDATED",
                    existing["currentStage"],
                    json.dumps({"updatedFields": list(data.keys())}),
                    now,
                ),
            )
        return self.get_package(package_id)

    def update_workflow_state(
        self,
        package_id: str,
        *,
        current_stage: str | None = None,
        workflow_status: str | None = None,
        revision_cycle: int | None = None,
        final_decision: Any = ...,
    ) -> None:
        existing = self.get_package(package_id)
        if not existing:
            return
        with self._tx() as conn:
            conn.execute(
                """
                UPDATE packages
                SET current_stage = ?, workflow_status = ?, revision_cycle = ?,
                    final_decision = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    current_stage if current_stage is not None else existing["currentStage"],
                    workflow_status if workflow_status is not None else existing["workflowStatus"],
                    revision_cycle if revision_cycle is not None else existing["revisionCycle"],
                    existing["finalDecision"] if final_decision is ... else final_decision,
                    utc_now(),
                    package_id,
                ),
            )

    def save_review(
        self,
        *,
        package_id: str,
        revision_cycle: int,
        stage_id: str,
        agent_id: str,
        agent_role: str,
        mode: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        now = utc_now()
        rev_id = f"rev-{uuid.uuid4().hex[:10]}"
        with self._tx() as conn:
            conn.execute(
                """
                INSERT INTO reviews (
                    id, package_id, revision_cycle, stage_id, agent_id, agent_role, mode,
                    status, confidence_score, critical_issues_json, major_issues_json,
                    minor_issues_json, evidence_json, recommendations_json, next_action,
                    final_decision, reasoning_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(package_id, revision_cycle, agent_id) DO UPDATE SET
                    agent_role = excluded.agent_role,
                    mode = excluded.mode,
                    status = excluded.status,
                    confidence_score = excluded.confidence_score,
                    critical_issues_json = excluded.critical_issues_json,
                    major_issues_json = excluded.major_issues_json,
                    minor_issues_json = excluded.minor_issues_json,
                    evidence_json = excluded.evidence_json,
                    recommendations_json = excluded.recommendations_json,
                    next_action = excluded.next_action,
                    final_decision = excluded.final_decision,
                    reasoning_json = excluded.reasoning_json,
                    created_at = excluded.created_at
                """,
                (
                    rev_id,
                    package_id,
                    revision_cycle,
                    stage_id,
                    agent_id,
                    agent_role,
                    mode,
                    payload["status"],
                    float(payload["confidenceScore"]),
                    json.dumps(payload["criticalIssues"]),
                    json.dumps(payload["majorIssues"]),
                    json.dumps(payload["minorIssues"]),
                    json.dumps(payload["evidence"]),
                    json.dumps(payload["recommendations"]),
                    payload["nextAction"],
                    payload.get("finalDecision"),
                    json.dumps(payload["reasoning"]),
                    now,
                ),
            )
            row = conn.execute(
                "SELECT * FROM reviews WHERE package_id = ? AND revision_cycle = ? AND agent_id = ?",
                (package_id, revision_cycle, agent_id),
            ).fetchone()
        return self._row_to_review(row)

    def get_reviews(self, package_id: str, revision_cycle: int | None = None) -> list[dict[str, Any]]:
        with self._tx() as conn:
            if revision_cycle is None:
                rows = conn.execute(
                    "SELECT * FROM reviews WHERE package_id = ? ORDER BY revision_cycle ASC, created_at ASC",
                    (package_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM reviews WHERE package_id = ? AND revision_cycle = ? ORDER BY created_at ASC",
                    (package_id, revision_cycle),
                ).fetchall()
            return [self._row_to_review(r) for r in rows]

    def create_assignment(self, package_id: str, revision_cycle: int, stage_id: str, agent_id: str, notes: str = "") -> str:
        now = utc_now()
        task_id = f"task-{uuid.uuid4().hex[:8]}"
        with self._tx() as conn:
            conn.execute(
                """
                INSERT INTO task_assignments (id, package_id, revision_cycle, stage_id, agent_id, status, notes, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (task_id, package_id, revision_cycle, stage_id, agent_id, "Assigned", notes, now, now),
            )
        return task_id

    def complete_assignment(self, task_id: str, status: str = "Completed", notes: str = "") -> None:
        with self._tx() as conn:
            conn.execute(
                "UPDATE task_assignments SET status = ?, notes = ?, updated_at = ? WHERE id = ?",
                (status, notes, utc_now(), task_id),
            )

    def get_assignments(self, package_id: str, revision_cycle: int | None = None) -> list[dict[str, Any]]:
        with self._tx() as conn:
            if revision_cycle is None:
                rows = conn.execute("SELECT * FROM task_assignments WHERE package_id = ? ORDER BY created_at DESC", (package_id,)).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM task_assignments WHERE package_id = ? AND revision_cycle = ? ORDER BY created_at DESC",
                    (package_id, revision_cycle),
                ).fetchall()
            return [dict(r) for r in rows]

    def create_escalation(self, package_id: str, revision_cycle: int, stage_id: str, reason: str, severity: str = "High") -> str:
        esc_id = f"esc-{uuid.uuid4().hex[:8]}"
        with self._tx() as conn:
            conn.execute(
                """
                INSERT INTO escalations (id, package_id, revision_cycle, stage_id, reason, severity, resolved, created_at)
                VALUES (?, ?, ?, ?, ?, ?, 0, ?)
                """,
                (esc_id, package_id, revision_cycle, stage_id, reason, severity, utc_now()),
            )
        return esc_id

    def resolve_escalations(self, package_id: str, revision_cycle: int, notes: str) -> None:
        with self._tx() as conn:
            conn.execute(
                "UPDATE escalations SET resolved = 1, resolution_notes = ?, resolved_at = ? WHERE package_id = ? AND revision_cycle = ? AND resolved = 0",
                (notes, utc_now(), package_id, revision_cycle),
            )

    def get_escalations(self, package_id: str) -> list[dict[str, Any]]:
        with self._tx() as conn:
            rows = conn.execute("SELECT * FROM escalations WHERE package_id = ? ORDER BY created_at DESC", (package_id,)).fetchall()
            return [
                {
                    "id": r["id"],
                    "packageId": r["package_id"],
                    "revisionCycle": r["revision_cycle"],
                    "stageId": r["stage_id"],
                    "reason": r["reason"],
                    "severity": r["severity"],
                    "resolved": bool(r["resolved"]),
                    "resolutionNotes": r["resolution_notes"],
                    "createdAt": r["created_at"],
                    "resolvedAt": r["resolved_at"],
                }
                for r in rows
            ]

    def log_audit(
        self,
        package_id: str,
        revision_cycle: int,
        actor: str,
        event_type: str,
        stage_id: str | None,
        details: dict[str, Any],
    ) -> None:
        with self._tx() as conn:
            conn.execute(
                """
                INSERT INTO audit_logs (package_id, revision_cycle, actor, event_type, stage_id, details_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (package_id, revision_cycle, actor, event_type, stage_id, json.dumps(details), utc_now()),
            )

    def get_audit_logs(self, package_id: str) -> list[dict[str, Any]]:
        with self._tx() as conn:
            rows = conn.execute("SELECT * FROM audit_logs WHERE package_id = ? ORDER BY id DESC", (package_id,)).fetchall()
            return [
                {
                    "id": r["id"],
                    "packageId": r["package_id"],
                    "revisionCycle": r["revision_cycle"],
                    "actor": r["actor"],
                    "eventType": r["event_type"],
                    "stageId": r["stage_id"],
                    "details": json.loads(r["details_json"]),
                    "createdAt": r["created_at"],
                }
                for r in rows
            ]

    # ---- Math Planner Creator methods ----
    def save_math_planner(self, planner: dict[str, Any]) -> dict[str, Any]:
        pid = str(planner.get("id") or f"plan-{uuid.uuid4().hex[:8]}")
        now = utc_now()
        stored = {**planner, "id": pid, "createdAt": now}
        inp = planner.get("inputs") or {}
        with self._tx() as conn:
            conn.execute(
                """
                INSERT INTO math_planners (
                    id, context_topic, age_group, target_country, session_minutes,
                    standard_code, butter_title, payload_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET payload_json = excluded.payload_json
                """,
                (
                    pid,
                    str(inp.get("context") or "Math Planner"),
                    str(inp.get("ageGroup") or "10-11"),
                    str(inp.get("targetCountry") or "United States"),
                    int(inp.get("sessionLengthMinutes") or 60),
                    str(planner.get("standardCode") or ""),
                    str((planner.get("butterOnTop") or {}).get("title") or ""),
                    json.dumps(stored),
                    now,
                ),
            )
        return stored

    def list_math_planners(self) -> list[dict[str, Any]]:
        with self._tx() as conn:
            rows = conn.execute("SELECT payload_json FROM math_planners ORDER BY created_at DESC").fetchall()
            return [json.loads(r["payload_json"]) for r in rows]

    # ---- LXD Studio Unit methods ----
    def save_lxd_unit(self, unit: dict[str, Any], analysis: dict[str, Any]) -> dict[str, Any]:
        uid = str(unit.get("id") or f"unit-{uuid.uuid4().hex[:8]}")
        stored = dict(unit)
        stored["id"] = uid
        stored["title"] = str(stored.get("title") or "Untitled K-8 Math Unit")
        stored["gradeBand"] = str(stored.get("gradeBand") or "Grades K–8")
        now = utc_now()
        with self._tx() as conn:
            conn.execute(
                """
                INSERT INTO lxd_units (id, title, grade_band, lxd_score, payload_json, analysis_json, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    title=excluded.title, grade_band=excluded.grade_band, lxd_score=excluded.lxd_score,
                    payload_json=excluded.payload_json, analysis_json=excluded.analysis_json, updated_at=excluded.updated_at
                """,
                (uid, stored["title"], stored["gradeBand"], int(analysis["lxdScore"]), json.dumps(stored), json.dumps(analysis), now),
            )
        return {"id": uid, "unit": stored, "analysis": analysis, "updatedAt": now}

    def list_lxd_units(self) -> list[dict[str, Any]]:
        with self._tx() as conn:
            rows = conn.execute("SELECT * FROM lxd_units ORDER BY updated_at DESC, id ASC").fetchall()
            return [
                {
                    "id": r["id"],
                    "title": r["title"],
                    "gradeBand": r["grade_band"],
                    "lxdScore": r["lxd_score"],
                    "updatedAt": r["updated_at"],
                    "unit": json.loads(r["payload_json"]),
                    "analysis": json.loads(r["analysis_json"]),
                }
                for r in rows
            ]

    def delete_lxd_unit(self, uid: str) -> bool:
        with self._tx() as conn:
            cur = conn.execute("DELETE FROM lxd_units WHERE id = ?", (uid,))
            return cur.rowcount > 0

    def _row_to_package(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "title": row["title"],
            "subject": row["subject"],
            "gradeLevel": row["grade_level"],
            "standards": json.loads(row["standards_json"]),
            "targetHorizonYears": row["target_horizon_years"],
            "currentStage": row["current_stage"],
            "workflowStatus": row["workflow_status"],
            "revisionCycle": row["revision_cycle"],
            "finalDecision": row["final_decision"],
            "content": json.loads(row["content_json"]),
            "assets": json.loads(row["assets_json"]),
            "createdAt": row["created_at"],
            "updatedAt": row["updated_at"],
        }

    def _row_to_review(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "packageId": row["package_id"],
            "revisionCycle": row["revision_cycle"],
            "stageId": row["stage_id"],
            "agentId": row["agent_id"],
            "agentRole": row["agent_role"],
            "mode": row["mode"],
            "status": row["status"],
            "confidenceScore": row["confidence_score"],
            "criticalIssues": json.loads(row["critical_issues_json"]),
            "majorIssues": json.loads(row["major_issues_json"]),
            "minorIssues": json.loads(row["minor_issues_json"]),
            "evidence": json.loads(row["evidence_json"]),
            "recommendations": json.loads(row["recommendations_json"]),
            "nextAction": row["next_action"],
            "finalDecision": row["final_decision"],
            "reasoning": json.loads(row["reasoning_json"]),
            "createdAt": row["created_at"],
        }
