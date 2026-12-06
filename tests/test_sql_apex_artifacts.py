"""Static validation tests for Oracle ADB SQL, PL/SQL, ORDS, Oracle APEX Export, and OCI Terraform artifacts."""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent


class SqlApexTerraformArtifactsTest(unittest.TestCase):
    def test_database_schema_seeds_plsql_and_ords_exist_and_align(self) -> None:
        schema = (ROOT_DIR / "database" / "01_schema.sql").read_text(encoding="utf-8")
        for tbl in (
            "edtech_oci_config",
            "edtech_agent_spec",
            "edtech_packages",
            "edtech_reviews",
            "edtech_assignments",
            "edtech_escalations",
            "edtech_audit_logs",
            "edtech_studio_versions",
            "edtech_studio_files",
            "edtech_math_planners",
            "edtech_lxd_skills",
            "edtech_lxd_units",
            "edtech_suite_dashboard_v",
        ):
            self.assertIn(tbl, schema)

        seeds = (ROOT_DIR / "database" / "02_seed_data.sql").read_text(encoding="utf-8")
        self.assertIn("pkg-ai-literacy-g8", seeds)
        self.assertIn("pkg-fractions-draft-g5", seeds)
        self.assertIn("g5_add_sub_fractions", seeds)

        plsql = (ROOT_DIR / "database" / "03_plsql_packages.sql").read_text(encoding="utf-8")
        self.assertIn("CREATE OR REPLACE PACKAGE edtech_apex_bridge_pkg", plsql)
        self.assertIn("apex_web_service.make_rest_request", plsql)

        ords = (ROOT_DIR / "database" / "04_ords_rest_modules.sql").read_text(encoding="utf-8")
        self.assertIn("ords.define_module", ords)
        self.assertIn("edtech.api.v1", ords)

    def test_apex_export_and_static_assets(self) -> None:
        apex_sql = (ROOT_DIR / "apex" / "f100_edtech_suite.sql").read_text(encoding="utf-8")
        self.assertIn("EdTech Curriculum Operations Suite", apex_sql)
        for p_id in ("p_id=>1", "p_id=>10", "p_id=>20", "p_id=>30", "p_id=>40", "p_id=>50"):
            self.assertIn(p_id, apex_sql)

        css = (ROOT_DIR / "apex" / "static_files" / "edtech_apex.css").read_text(encoding="utf-8")
        js = (ROOT_DIR / "apex" / "static_files" / "edtech_apex.js").read_text(encoding="utf-8")
        self.assertIn(".kid-q-card", css)
        self.assertIn("renderKidQuestionBank", js)
        self.assertIn("renderMathSvg", js)

    def test_oci_terraform_and_docker_artifacts(self) -> None:
        tf_main = (ROOT_DIR / "oci_terraform" / "main.tf").read_text(encoding="utf-8")
        self.assertIn("oci_database_autonomous_database", tf_main)
        self.assertIn("oci_objectstorage_bucket", tf_main)
        self.assertIn("oci_core_instance", tf_main)
        self.assertIn("generative-ai-family", tf_main)

        dockerfile = (ROOT_DIR / "oci_service" / "Dockerfile").read_text(encoding="utf-8")
        self.assertIn("app_server.py", dockerfile)


if __name__ == "__main__":
    unittest.main()
