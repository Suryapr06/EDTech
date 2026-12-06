# EdTech Curriculum Operations Suite — OCI + Oracle APEX Architecture

This repository packages **all four EdTech Curriculum Operations tools** into a production-ready **Oracle Cloud Infrastructure (OCI) + Oracle Autonomous Database + ORDS + Oracle APEX** solution:

1. **Tool 1 — 14-Agent 5-Stage Curriculum Quality Gate Orchestrator**
   - Enforces the canonical 14-agent specification (`oci_service/config/agent_spec.json`), 12-question `commonReasoningFramework`, parallel Stage 3 asset reviews (`pdfReviewer`, `imageReviewer`, `figmaReviewer`), confidence thresholds (`>= 90%`), max revision cycles (`5`), escalations, and immutable audit logs (`EDTECH_AUDIT_LOGS`).
2. **Tool 2 — Content Studio & OCI Object Storage Vault**
   - Generates curriculum bundles, auto-classifies/segregates files into `01_lesson_plans/`–`08_agent_reviews_and_audit/`, tracks `versions/vN/`, promotes the final approved version to `master/`, and mirrors artifacts to **OCI Object Storage** (with local fallback).
3. **Tool 3 — Country-Aligned Mathematics Planner Creator**
   - Supports 8 international curricula (`United States`, `United Kingdom`, `India`, `Singapore`, `Australia`, `Canada`, `Finland`, `UAE / International (IB)`), proportional session timeboxes, cross-country **"Butter on Top"** concepts, live Wikipedia/DuckDuckGo research, unconventional learning-science gems, and full justifications.
4. **Tool 4 — K-8 Math Planner & LXD Studio + Kid-Level Interactive Question Bank**
   - Converts free-form planner thoughts into visual CPA lessons, inline SVG math models, Kid-Level Interactive Question Banks with misconception coaching, K-8 prerequisite dependency graphs, pacing/fatigue/DOK rigor analytics, data-driven Tier-2 remediation, and standalone **Interactive HTML / Print-to-PDF** packets.

---

## Architecture Overview

```text
Oracle APEX App 100 (Pages 1, 10, 20, 30, 40, 50)
   │  ├── SQL / Interactive Grids ──► Oracle Autonomous Database (EDTECH_* tables)
   │  ├── PL/SQL Bridge (EDTECH_APEX_BRIDGE_PKG / APEX_WEB_SERVICE)
   │  └── Static Assets (edtech_apex.css + edtech_apex.js for SVG & Kid Bank)
   ▼
ORDS RESTful Services (/ords/edtech/api/v1/*)
   │
   ▼
OCI Compute / Container Python Microservice (oci_service/app_server.py :8080)
   ├── Persistence Adapter: Oracle Autonomous DB (oracledb) or SQLite fallback
   ├── AI Router: Deterministic Engine | OCI Generative AI | OpenAI/Gemini Compatible
   └── Storage Vault: OCI Object Storage Bucket (01..08, versions/vN, master/)
```

---

## Repository Layout

```text
d:\APEX_DEmo_Projects\
├── database/
│   ├── 01_schema.sql               # Oracle ADB tables, JSON constraints & dashboard view
│   ├── 02_seed_data.sql            # Seeded OCI config, agent spec, packages & K-8 skill graph
│   ├── 03_plsql_packages.sql       # EDTECH_APEX_BRIDGE_PKG (APEX_WEB_SERVICE + DB sync)
│   ├── 04_ords_rest_modules.sql    # ORDS REST endpoints (/ords/edtech/api/v1/*)
│   └── install_all.sql             # Master SQLcl / SQL*Plus installer
├── apex/
│   ├── f100_edtech_suite.sql       # Importable Oracle APEX Application 100 export
│   ├── static_files/
│   │   ├── edtech_apex.css         # Universal Theme styles for SVG models & Kid Bank
│   │   └── edtech_apex.js          # SVG renderer, Kid Question Bank & HTML/PDF exporter
│   └── APEX_BUILD_GUIDE.md         # Static files, REST Data Sources & ACL setup guide
├── oci_service/
│   ├── config/agent_spec.json      # Canonical 14-agent specification
│   ├── edtech_core/                # Unified Python backend for Tools 1–4 + OCI adapters
│   ├── app_server.py               # Unified REST server (/api/v1/*)
│   ├── Dockerfile                  # OCI Container Image
│   ├── requirements.txt            # oci + oracledb SDKs
│   └── .env.example                # Environment configuration template
├── oci_terraform/
│   ├── main.tf                     # VCN, Autonomous DB (ATP), Object Storage, Compute, IAM
│   ├── variables.tf                # Compartment, Tenancy, Region, Free Tier toggle
│   ├── outputs.tf                  # APEX URL, ORDS URL, Bucket & Microservice IP
│   ├── terraform.tfvars.example    # Sample variable values
│   └── cloud-init.yaml             # Compute VM systemd bootstrap
├── scripts/
│   ├── deploy_oci.ps1              # PowerShell Terraform deployment helper
│   └── run_local_preview.py        # Local offline launcher (http://127.0.0.1:8080)
└── tests/
    ├── test_oci_suite.py           # End-to-end tests for all 4 tools & OCI adapters
    └── test_sql_apex_artifacts.py  # Validation of SQL, ORDS, APEX & Terraform artifacts
```

---

## Quick Verification (Local / Offline)

Run the full automated test suite:

```powershell
cd d:\APEX_DEmo_Projects
python -m unittest discover -s tests -v
```

Start the unified OCI microservice locally for preview or local APEX testing:

```powershell
python scripts\run_local_preview.py
```

See [DEPLOYMENT_CHECKLIST.md](DEPLOYMENT_CHECKLIST.md) and [apex/APEX_BUILD_GUIDE.md](apex/APEX_BUILD_GUIDE.md) for live OCI + Autonomous Database + Oracle APEX deployment steps.
