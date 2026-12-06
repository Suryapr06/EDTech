"""Comprehensive Unit & HTTP Integration Tests for the Unified OCI + APEX EdTech Microservice (Tools 1-4)."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
OCI_SERVICE_DIR = ROOT_DIR / "oci_service"
if str(OCI_SERVICE_DIR) not in sys.path:
    sys.path.insert(0, str(OCI_SERVICE_DIR))

from app_server import UnifiedOciHandler  # noqa: E402
from edtech_core.db_adapter import SuiteDataStore  # noqa: E402
from edtech_core.lxd_knowledge import SAMPLE_UNIT_PLANS  # noqa: E402
from edtech_core.lxd_ops import (  # noqa: E402
    analyze_curriculum_plan,
    auto_fix_curriculum_plan,
    insert_remediation_lesson,
)
from edtech_core.lxd_thoughts import generate_unit_from_thoughts, render_standalone_html  # noqa: E402
from edtech_core.oci_genai import extract_json_object, resolve_ai_mode  # noqa: E402
from edtech_core.oci_storage import SEGREGATED_FOLDERS, StudioVaultStorage  # noqa: E402
from edtech_core.orchestrator_engine import MasterOrchestrator, WorkflowGateError  # noqa: E402
from edtech_core.planner_creator import generate_justified_math_planner  # noqa: E402
from edtech_core.studio_service import ContentStudioService  # noqa: E402


class _MockSocket:
    def __init__(self, raw_request: bytes) -> None:
        self._rfile = io.BytesIO(raw_request)
        self._wfile = io.BytesIO()

    def makefile(self, mode: str, *args, **kwargs):
        return self._rfile if "r" in mode else self._wfile

    def sendall(self, data: bytes) -> None:
        self._wfile.write(data)


class OciSuiteUnitTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tmp.name)
        self.store = SuiteDataStore(db_path=self.tmp_path / "suite.db")
        self.vault = StudioVaultStorage(self.tmp_path / "vault")
        self.orch = MasterOrchestrator(self.store)
        self.studio = ContentStudioService(self.store, self.vault)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_tool1_orchestrator_gates_and_full_pipeline(self) -> None:
        # Cannot skip Stage 1 -> Stage 2
        with self.assertRaises(WorkflowGateError) as ctx:
            self.orch.run_stage("pkg-ai-literacy-g8", "instructional_sme")
        self.assertEqual(ctx.exception.status_code, 409)

        # Strong sample package passes all 5 stages & 14 agents
        snap = self.orch.run_pipeline("pkg-ai-literacy-g8")
        self.assertEqual(snap["package"]["finalDecision"], "Approved")
        self.assertEqual(len(snap["currentCycleReviews"]), 13)
        self.assertTrue(all(s["gate"]["passed"] for s in snap["stages"]))

        # Weak draft blocks and allows revision cycle
        weak_snap = self.orch.run_pipeline("pkg-fractions-draft-g5")
        self.assertNotEqual(weak_snap["package"]["finalDecision"], "Approved")
        rev_snap = self.orch.start_revision_cycle("pkg-fractions-draft-g5", notes="Adding CPA models")
        self.assertEqual(rev_snap["package"]["revisionCycle"], 2)

    def test_tool2_content_studio_segregation_versioning_and_master(self) -> None:
        res = self.studio.generate_and_segregate(
            {"title": "OCI Ratios Lab", "subject": "Mathematics", "gradeLevel": "Grade 6"},
            run_quality_gate=True,
            promote_to_master=True,
        )
        self.assertEqual(res["version"]["version"], 1)
        self.assertEqual(res["version"]["gateSummary"]["finalDecision"], "Approved")
        self.assertEqual(res["masterManifest"]["masterVersion"], 1)

        vault_root = self.tmp_path / "vault"
        for folder in SEGREGATED_FOLDERS:
            self.assertTrue((vault_root / folder).is_dir())
            self.assertGreaterEqual(len(list((vault_root / folder).iterdir())), 1)
        self.assertTrue((vault_root / "master" / "MASTER_MANIFEST.json").is_file())

        # Path traversal blocked
        with self.assertRaises(ValueError):
            self.vault.put_object(vault_root, "../../escape.txt", "blocked")

    def test_tool3_math_planner_creator_and_export(self) -> None:
        planner = generate_justified_math_planner(
            {
                "context": "Equivalent Fractions",
                "ageGroup": "8-9",
                "targetCountry": "India",
                "sessionLengthMinutes": 45,
                "additionalContext": "Zero screens, bilingual ELL learners",
                "enableWebResearch": False,
            },
            mode="local",
        )
        self.assertEqual(sum(tb["minutes"] for tb in planner["timeboxes"]), 45)
        self.assertIn("Singapore", planner["butterOnTop"]["originCountries"])
        self.assertIn("Zero-Screen Compliance", planner["orchestratorPackage"]["content"]["lessonPlan"])
        self.assertGreaterEqual(len(planner["justificationMatrix"]), 5)

    def test_tool4_lxd_studio_autofix_thoughts_and_html_export(self) -> None:
        flawed = SAMPLE_UNIT_PLANS[0]
        analysis = analyze_curriculum_plan(flawed)
        self.assertFalse(analysis["sequenceValid"])
        self.assertEqual(analysis["engagementSummary"]["fatigueRisk"], "High")

        fixed = auto_fix_curriculum_plan(flawed)
        fixed_analysis = analyze_curriculum_plan(fixed)
        self.assertTrue(fixed_analysis["sequenceValid"])
        self.assertEqual(fixed_analysis["engagementSummary"]["fatigueRisk"], "Low")

        rem = insert_remediation_lesson(fixed, "g3_unit_fractions")
        self.assertTrue(rem["lessons"][0]["isRemediationLesson"])

        unit = generate_unit_from_thoughts(
            {
                "thoughts": "Teach Grade 4 fractions with paper folding strips and pizza shares.",
                "grade": "4",
                "domain": "Auto",
                "kidTheme": "Bakery & Recipe Lab",
                "durationMinutes": 50,
                "lessonCount": 3,
                "questionCount": 4,
            }
        )
        u_analysis = analyze_curriculum_plan(unit)
        self.assertTrue(u_analysis["sequenceValid"])
        self.assertGreaterEqual(len(u_analysis["questionBank"]), 3)
        html_doc = render_standalone_html(unit, u_analysis)
        self.assertIn("<svg", html_doc)
        self.assertIn("Print / Save PDF", html_doc)

    def test_oci_genai_router_helpers(self) -> None:
        self.assertEqual(resolve_ai_mode("oci_genai"), "oci_genai")
        self.assertEqual(resolve_ai_mode("local"), "local")
        parsed = extract_json_object('```json\n{"status": "Pass", "confidenceScore": 95}\n```')
        self.assertEqual(parsed["status"], "Pass")


class UnifiedHttpApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tmp.name)
        store = SuiteDataStore(db_path=self.tmp_path / "api_suite.db")
        vault = StudioVaultStorage(self.tmp_path / "api_vault")
        UnifiedOciHandler.configure(store, vault)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _req(self, path: str, method: str = "GET", body: dict | None = None) -> tuple[int, dict]:
        payload = json.dumps(body).encode("utf-8") if body is not None else b""
        headers = f"{method} {path} HTTP/1.1\r\nHost: localhost\r\nContent-Length: {len(payload)}\r\nContent-Type: application/json\r\n\r\n"
        sock = _MockSocket(headers.encode("utf-8") + payload)
        UnifiedOciHandler(sock, ("127.0.0.1", 0), None)
        raw_resp = sock._wfile.getvalue().decode("utf-8", errors="replace")
        head, _, resp_body = raw_resp.partition("\r\n\r\n")
        status_code = int(head.splitlines()[0].split()[1])
        return status_code, json.loads(resp_body) if resp_body.strip() else {}

    def test_end_to_end_unified_api_across_all_4_tools(self) -> None:
        code, health = self._req("/api/v1/health")
        self.assertEqual(code, 200)
        self.assertEqual(health["status"], "ok")

        # Tool 1: Run pipeline
        code, snap = self._req("/api/v1/orchestrator/packages/pkg-ai-literacy-g8/run-pipeline", method="POST", body={"mode": "local"})
        self.assertEqual(code, 200)
        self.assertEqual(snap["package"]["finalDecision"], "Approved")

        # Tool 2: Generate & segregate in Studio
        code, studio_res = self._req(
            "/api/v1/studio/generate",
            method="POST",
            body={"title": "APEX Geometry Studio", "subject": "Mathematics", "gradeLevel": "Grade 5"},
        )
        self.assertEqual(code, 200)
        self.assertEqual(studio_res["masterManifest"]["masterVersion"], 1)

        # Tool 3: Generate Math Planner & export to Orchestrator
        code, plan_res = self._req(
            "/api/v1/planner/generate",
            method="POST",
            body={"context": "Ratios", "ageGroup": "10-11", "targetCountry": "Singapore", "sessionLengthMinutes": 60, "enableWebResearch": False},
        )
        self.assertEqual(code, 200)
        self.assertEqual(plan_res["planner"]["meta"]["targetCountry"], "Singapore")

        code, orch_res = self._req("/api/v1/planner/send-orchestrator", method="POST", body={"planner": plan_res["planner"]})
        self.assertEqual(code, 200)
        self.assertEqual(orch_res["snapshot"]["package"]["finalDecision"], "Approved")

        # Tool 4: Generate from thoughts & export HTML
        code, lxd_res = self._req(
            "/api/v1/lxd/generate-from-thoughts",
            method="POST",
            body={"thoughts": "Mental compensation 39+26 with space jumps", "grade": "2", "kidTheme": "Space Explorer"},
        )
        self.assertEqual(code, 200)
        self.assertTrue(lxd_res["analysis"]["sequenceValid"])

        code, html_res = self._req("/api/v1/lxd/export-html", method="POST", body={"unit": lxd_res["unit"]})
        self.assertEqual(code, 200)
        self.assertIn("<svg", html_res["html"])


if __name__ == "__main__":
    unittest.main()
