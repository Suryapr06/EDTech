"""Unified OCI Microservice HTTP API Server backing Oracle APEX & Autonomous Database."""

from __future__ import annotations

import argparse
import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from edtech_core.db_adapter import SuiteDataStore
from edtech_core.lxd_knowledge import K8_SKILL_GRAPH, PLANNER_LXD_PILLARS, SAMPLE_UNIT_PLANS
from edtech_core.lxd_ops import (
    analyze_curriculum_plan,
    auto_fix_curriculum_plan,
    build_orchestrator_bundle_from_unit,
    insert_remediation_lesson,
)
from edtech_core.lxd_thoughts import THEME_SETTINGS, generate_unit_from_thoughts, render_standalone_html
from edtech_core.oci_storage import StudioVaultStorage
from edtech_core.orchestrator_engine import MasterOrchestrator, WorkflowGateError
from edtech_core.orchestrator_spec import WORKFLOW_STAGES, save_workflow_rules
from edtech_core.planner_creator import generate_justified_math_planner
from edtech_core.planner_knowledge import AGE_GROUP_PROFILES, COUNTRY_PROFILES
from edtech_core.studio_service import ContentStudioService, slugify

SERVICE_ROOT = Path(__file__).resolve().parent
DEFAULT_VAULT_ROOT = SERVICE_ROOT / "studio_vault"


class UnifiedOciHandler(BaseHTTPRequestHandler):
    """Unified REST API serving Tools 1-4 for Oracle APEX REST Data Sources & APEX_WEB_SERVICE."""

    server_version = "EdTechOCIAPEXSuite/1.0"
    store: SuiteDataStore = SuiteDataStore()
    vault: StudioVaultStorage = StudioVaultStorage(DEFAULT_VAULT_ROOT)
    orchestrator: MasterOrchestrator = MasterOrchestrator(store)
    studio: ContentStudioService = ContentStudioService(store, vault)

    @classmethod
    def configure(cls, store: SuiteDataStore, vault: StudioVaultStorage) -> None:
        cls.store = store
        cls.vault = vault
        cls.orchestrator = MasterOrchestrator(store)
        cls.studio = ContentStudioService(store, vault)
        # Seed sample LXD units if empty
        if not cls.store.list_lxd_units():
            for unit in SAMPLE_UNIT_PLANS:
                cls.store.save_lxd_unit(unit, analyze_curriculum_plan(unit))

    def log_message(self, format: str, *args: Any) -> None:
        print(f"[{self.log_date_time_string()}] {format % args}")

    def _send_json(self, status: int, payload: Any) -> None:
        raw = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _send_html(self, status: int, html_text: str) -> None:
        raw = html_text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length") or 0)
        if length == 0:
            return {}
        data = json.loads(self.rfile.read(length).decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Request body must be a JSON object.")
        return data

    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        qs = parse_qs(parsed.query)

        try:
            if path in ("/", "/index.html"):
                self._send_html(HTTPStatus.OK, self._render_status_page())
                return

            if path == "/api/v1/health":
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "status": "ok",
                        "service": "oci_edtech_apex_microservice",
                        "dbBackend": self.store.backend_mode,
                        "ociStorageEnabled": self.vault.oci_enabled,
                        "ociBucket": self.vault.oci_bucket or "local-mirror",
                        "defaultAiMode": os.getenv("DEFAULT_AI_MODE", "local"),
                    },
                )
                return

            # ---- Tool 1: 14-Agent Orchestrator ----
            if path == "/api/v1/spec":
                self._send_json(HTTPStatus.OK, {"spec": self.orchestrator.get_spec(), "stages": WORKFLOW_STAGES})
                return
            if path == "/api/v1/orchestrator/packages":
                self._send_json(HTTPStatus.OK, {"packages": self.store.list_packages()})
                return
            if path.startswith("/api/v1/orchestrator/packages/"):
                parts = [p for p in path.split("/") if p]
                # ['api', 'v1', 'orchestrator', 'packages', '<id>', ...]
                if len(parts) == 5:
                    self._send_json(HTTPStatus.OK, self.orchestrator.get_workflow_snapshot(parts[4]))
                    return
                if len(parts) == 6 and parts[5] == "export":
                    snap = self.orchestrator.get_workflow_snapshot(parts[4])
                    self._send_json(HTTPStatus.OK, {"exportedAt": snap["package"]["updatedAt"], "spec": self.orchestrator.get_spec(), **snap})
                    return

            # ---- Tool 2: Content Studio & OCI Vault ----
            if path == "/api/v1/studio/workspace":
                root_arg = qs.get("root", [None])[0]
                self._send_json(HTTPStatus.OK, self.studio.get_workspace_summary(root_arg))
                return
            if path == "/api/v1/studio/file":
                root_arg = qs.get("root", [None])[0]
                rel_path = qs.get("path", [""])[0]
                self._send_json(HTTPStatus.OK, self.studio.read_workspace_file(rel_path, root_arg))
                return

            # ---- Tool 3: Country Math Planner Creator ----
            if path == "/api/v1/planner/options":
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "countries": list(COUNTRY_PROFILES.keys()),
                        "countryProfiles": COUNTRY_PROFILES,
                        "ageGroups": AGE_GROUP_PROFILES,
                    },
                )
                return
            if path == "/api/v1/planner/history":
                self._send_json(HTTPStatus.OK, {"planners": self.store.list_math_planners()})
                return

            # ---- Tool 4: K-8 Math Planner & LXD Studio ----
            if path == "/api/v1/lxd/meta":
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "pillars": PLANNER_LXD_PILLARS,
                        "skillGraph": K8_SKILL_GRAPH,
                        "sampleUnits": SAMPLE_UNIT_PLANS,
                        "themes": list(THEME_SETTINGS.keys()),
                    },
                )
                return
            if path == "/api/v1/lxd/units":
                self._send_json(HTTPStatus.OK, {"units": self.store.list_lxd_units()})
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Endpoint '{path}' not found."})
        except WorkflowGateError as exc:
            self._send_json(exc.status_code, {"error": str(exc)})
        except ValueError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except Exception as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"Server error: {exc}"})

    def do_POST(self) -> None:
        path = unquote(urlparse(self.path).path)
        try:
            body = self._read_json_body()

            # ---- Tool 1: 14-Agent Orchestrator ----
            if path == "/api/v1/orchestrator/packages":
                pkg = self.store.create_package(body)
                self._send_json(HTTPStatus.CREATED, self.orchestrator.get_workflow_snapshot(pkg["id"]))
                return
            if path.startswith("/api/v1/orchestrator/packages/"):
                parts = [p for p in path.split("/") if p]
                if len(parts) == 6:
                    pkg_id, action = parts[4], parts[5]
                    if action == "run-stage":
                        snap = self.orchestrator.run_stage(
                            pkg_id,
                            str(body.get("stageId") or ""),
                            mode=str(body.get("mode") or "local"),
                            llm_config=body.get("llmConfig"),
                        )
                        self._send_json(HTTPStatus.OK, snap)
                        return
                    if action == "run-pipeline":
                        snap = self.orchestrator.run_pipeline(
                            pkg_id,
                            mode=str(body.get("mode") or "local"),
                            llm_config=body.get("llmConfig"),
                        )
                        self._send_json(HTTPStatus.OK, snap)
                        return
                    if action == "manual-review":
                        snap = self.orchestrator.submit_manual_review(
                            pkg_id,
                            str(body.get("stageId") or ""),
                            str(body.get("agentId") or ""),
                            body.get("review") or {},
                        )
                        self._send_json(HTTPStatus.OK, snap)
                        return
                    if action == "revise":
                        snap = self.orchestrator.start_revision_cycle(pkg_id, notes=str(body.get("notes") or ""))
                        self._send_json(HTTPStatus.OK, snap)
                        return

            # ---- Tool 2: Content Studio & OCI Vault ----
            if path == "/api/v1/studio/generate":
                res = self.studio.generate_and_segregate(
                    body,
                    root_dir=body.get("rootPath"),
                    mode=str(body.get("mode") or "local"),
                    llm_config=body.get("llmConfig"),
                    run_quality_gate=bool(body.get("runQualityGate", True)),
                    promote_to_master=bool(body.get("promoteToMaster", True)),
                )
                self._send_json(HTTPStatus.OK, res)
                return
            if path == "/api/v1/studio/segregate/preview":
                items = self.studio.preview_segregation(body.get("rootPath"), body.get("sourceDir"))
                self._send_json(HTTPStatus.OK, {"items": items})
                return
            if path == "/api/v1/studio/segregate/run":
                res = self.studio.run_segregation(
                    body.get("rootPath"),
                    body.get("sourceDir"),
                    move_files=bool(body.get("moveFiles", False)),
                )
                self._send_json(HTTPStatus.OK, res)
                return
            if path == "/api/v1/studio/inbox-file":
                root = self.vault.ensure_layout(body.get("rootPath"))
                fname = Path(str(body.get("fileName") or "uploaded.md")).name
                meta = self.vault.put_object(root, f"_inbox/{fname}", str(body.get("content") or ""))
                self._send_json(HTTPStatus.OK, {"saved": meta, "workspace": self.studio.get_workspace_summary(root)})
                return
            if path == "/api/v1/studio/master/promote":
                ver = int(body.get("version") or 1)
                manifest = self.studio.promote_version_to_master(ver, body.get("rootPath"))
                self._send_json(HTTPStatus.OK, {"manifest": manifest, "workspace": self.studio.get_workspace_summary(body.get("rootPath"))})
                return

            # ---- Tool 3: Country Math Planner Creator ----
            if path == "/api/v1/planner/generate":
                user_input = body.get("input") if isinstance(body.get("input"), dict) else body
                planner = generate_justified_math_planner(
                    user_input,
                    mode=str(body.get("mode") or "local"),
                    llm_config=body.get("llmConfig"),
                )
                saved = self.store.save_math_planner(planner)
                self._send_json(HTTPStatus.OK, {"planner": saved})
                return
            if path == "/api/v1/planner/export-studio":
                planner = body.get("planner") if isinstance(body.get("planner"), dict) else body
                bundle = planner["orchestratorPackage"]
                just_md = "# Pedagogical & Standard Justification Matrix\n\n" + "\n\n".join(
                    f"## {j['section']}\n- **Decision:** {j['decision']}\n- **Justification:** {j['justification']}"
                    for j in planner.get("justificationMatrix", [])
                )
                tag = slugify(bundle["title"])
                res = self.studio.publish_bundle_to_studio(
                    bundle,
                    root_dir=body.get("rootPath"),
                    run_quality_gate=bool(body.get("runQualityGate", True)),
                    promote_to_master=bool(body.get("promoteToMaster", True)),
                    extra_files={f"{tag}_justification_matrix.md": ("08_agent_reviews_and_audit", just_md)},
                )
                self._send_json(HTTPStatus.OK, res)
                return
            if path == "/api/v1/planner/send-orchestrator":
                planner = body.get("planner") if isinstance(body.get("planner"), dict) else body
                snap = self.studio.run_gate_on_bundle(planner["orchestratorPackage"], mode=str(body.get("mode") or "local"), llm_config=body.get("llmConfig"))
                self._send_json(HTTPStatus.OK, {"snapshot": snap})
                return

            # ---- Tool 4: K-8 Math Planner & LXD Studio ----
            if path == "/api/v1/lxd/generate-from-thoughts":
                unit = generate_unit_from_thoughts(body)
                analysis = analyze_curriculum_plan(unit)
                saved = self.store.save_lxd_unit(unit, analysis)
                self._send_json(HTTPStatus.OK, saved)
                return
            if path == "/api/v1/lxd/analyze":
                unit = body.get("unit") if isinstance(body.get("unit"), dict) else body
                self._send_json(HTTPStatus.OK, {"analysis": analyze_curriculum_plan(unit)})
                return
            if path == "/api/v1/lxd/autofix":
                unit = body.get("unit") if isinstance(body.get("unit"), dict) else body
                fixed = auto_fix_curriculum_plan(unit)
                analysis = analyze_curriculum_plan(fixed)
                self._send_json(HTTPStatus.OK, {"unit": fixed, "analysis": analysis})
                return
            if path == "/api/v1/lxd/remediate":
                unit = body.get("unit") if isinstance(body.get("unit"), dict) else {}
                updated = insert_remediation_lesson(unit, str(body.get("skillId") or ""))
                analysis = analyze_curriculum_plan(updated)
                self._send_json(HTTPStatus.OK, {"unit": updated, "analysis": analysis})
                return
            if path == "/api/v1/lxd/units":
                unit = body.get("unit") if isinstance(body.get("unit"), dict) else body
                analysis = analyze_curriculum_plan(unit)
                saved = self.store.save_lxd_unit(unit, analysis)
                self._send_json(HTTPStatus.OK, saved)
                return
            if path == "/api/v1/lxd/export-html":
                unit = body.get("unit") if isinstance(body.get("unit"), dict) else body
                analysis = analyze_curriculum_plan(unit)
                html_doc = render_standalone_html(unit, analysis)
                self._send_json(HTTPStatus.OK, {"filename": f"{unit.get('id', 'k8_math_planner')}.html", "html": html_doc})
                return
            if path == "/api/v1/lxd/export-studio":
                unit = body.get("unit") if isinstance(body.get("unit"), dict) else body
                analysis = analyze_curriculum_plan(unit)
                bundle = build_orchestrator_bundle_from_unit(unit, analysis)
                html_doc = render_standalone_html(unit, analysis)
                tag = slugify(bundle["title"])
                res = self.studio.publish_bundle_to_studio(
                    bundle,
                    root_dir=body.get("rootPath"),
                    run_quality_gate=bool(body.get("runQualityGate", True)),
                    promote_to_master=bool(body.get("promoteToMaster", True)),
                    extra_files={f"{tag}_kid_packet.html": ("07_media_and_pdf_specs", html_doc)},
                )
                self._send_json(HTTPStatus.OK, res)
                return
            if path == "/api/v1/lxd/send-orchestrator":
                unit = body.get("unit") if isinstance(body.get("unit"), dict) else body
                analysis = analyze_curriculum_plan(unit)
                bundle = build_orchestrator_bundle_from_unit(unit, analysis)
                snap = self.studio.run_gate_on_bundle(bundle)
                self._send_json(HTTPStatus.OK, {"snapshot": snap})
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Endpoint '{path}' not found."})
        except WorkflowGateError as exc:
            self._send_json(exc.status_code, {"error": str(exc)})
        except ValueError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except Exception as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"Server error: {exc}"})

    def do_PUT(self) -> None:
        path = unquote(urlparse(self.path).path)
        try:
            body = self._read_json_body()
            if path == "/api/v1/spec/rules":
                spec = save_workflow_rules(body, self.orchestrator.spec_path)
                self._send_json(HTTPStatus.OK, {"workflowRules": spec["workflowRules"]})
                return
            if path.startswith("/api/v1/orchestrator/packages/"):
                pkg_id = path.split("/")[-1]
                updated = self.store.update_package_content(pkg_id, body)
                if not updated:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Package '{pkg_id}' not found."})
                    return
                self._send_json(HTTPStatus.OK, self.orchestrator.get_workflow_snapshot(pkg_id))
                return
            if path == "/api/v1/studio/file":
                saved = self.studio.write_workspace_file(str(body.get("relativePath") or ""), str(body.get("content") or ""), body.get("rootPath"))
                self._send_json(HTTPStatus.OK, saved)
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Endpoint '{path}' not found."})
        except ValueError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except Exception as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"Server error: {exc}"})

    def do_DELETE(self) -> None:
        path = unquote(urlparse(self.path).path)
        prefix = "/api/v1/lxd/units/"
        if path.startswith(prefix):
            uid = path[len(prefix) :].strip()
            if self.store.delete_lxd_unit(uid):
                self._send_json(HTTPStatus.OK, {"deleted": uid})
            else:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unit '{uid}' not found."})
            return
        self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Endpoint '{path}' not found."})

    def _render_status_page(self) -> str:
        return """<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><title>EdTech OCI + APEX Microservice</title>
<style>body{font-family:Segoe UI,Arial,sans-serif;background:#0b1120;color:#eef3ff;padding:32px;max-width:900px;margin:0 auto}
.card{background:#131c31;border:1px solid #2a395d;border-radius:10px;padding:20px;margin-top:16px}
code{background:#1a2540;padding:2px 6px;border-radius:4px;color:#93c5fd}</style></head>
<body>
<h1>EdTech Curriculum Operations Suite — OCI Microservice</h1>
<p>Unified REST API backing Oracle APEX Application 100, Autonomous Database, OCI Object Storage, and OCI Generative AI.</p>
<div class="card"><h3>Active Endpoints</h3><ul>
<li><code>GET /api/v1/health</code> — Health & OCI backend status</li>
<li><code>GET/POST /api/v1/orchestrator/packages</code> — Tool 1: 14-Agent 5-Stage Orchestrator</li>
<li><code>GET/POST /api/v1/studio/*</code> — Tool 2: Content Studio & OCI Object Storage Vault</li>
<li><code>GET/POST /api/v1/planner/*</code> — Tool 3: Country Math Planner Creator</li>
<li><code>GET/POST /api/v1/lxd/*</code> — Tool 4: K-8 Math Planner & LXD Studio + Kid Question Bank</li>
</ul></div></body></html>"""


def create_oci_server(
    host: str = "0.0.0.0",
    port: int = 8080,
    store: SuiteDataStore | None = None,
    vault: StudioVaultStorage | None = None,
) -> ThreadingHTTPServer:
    s = store or SuiteDataStore()
    v = vault or StudioVaultStorage(DEFAULT_VAULT_ROOT)
    UnifiedOciHandler.configure(s, v)
    return ThreadingHTTPServer((host, port), UnifiedOciHandler)


def main() -> None:
    parser = argparse.ArgumentParser(description="EdTech OCI + APEX Unified Microservice")
    parser.add_argument("--host", default=os.getenv("HOST", "0.0.0.0"))
    parser.add_argument("--port", type=int, default=int(os.getenv("PORT", "8080")))
    args = parser.parse_args()
    srv = create_oci_server(args.host, args.port)
    print(f"EdTech OCI + APEX Microservice running on http://{args.host}:{args.port}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down OCI Microservice.")
        srv.server_close()


if __name__ == "__main__":
    main()
