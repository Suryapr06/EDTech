# Oracle APEX Application 100 — Build, Import & REST Wiring Guide

This guide covers importing and wiring **Application 100 (`EdTech Curriculum Operations Suite`)** inside Oracle Autonomous Database's built-in **Oracle APEX** workspace.

---

## 1. Import Static Files into APEX Shared Components

Upload both files from `apex/static_files/` into **Shared Components → Static Application Files**:
- `#APP_FILES#edtech_apex.css`
- `#APP_FILES#edtech_apex.js`

Reference them in **User Interface → CSS / JavaScript File URLs** so every page can render SVG math models (`EdTechApex.renderMathSvg`), the interactive Kid-Level Question Bank (`EdTechApex.renderKidQuestionBank`), and instant HTML/PDF downloads (`EdTechApex.downloadHtmlFile`).

---

## 2. Configure REST Data Sources (Connecting APEX to OCI Python Microservice)

In **Shared Components → REST Data Sources**, create a base HTTP Data Source pointing to your OCI Microservice endpoint (e.g., `http://<microservice_public_ip>:8080/api/v1/`):

| APEX Page | Tool | REST Path / PL/SQL Bridge |
| --- | --- | --- |
| Page 1 | Suite Command Center | SQL View `edtech_suite_dashboard_v` |
| Page 10 | 14-Agent Orchestrator | `POST /orchestrator/packages/:id/run-pipeline` via `edtech_apex_bridge_pkg.run_pipeline_via_oci` |
| Page 20 | Content Studio & OCI Vault | `POST /studio/generate`, `POST /studio/master/promote` via `edtech_apex_bridge_pkg.studio_generate_via_oci` |
| Page 30 | Country Math Planner Creator | `POST /planner/generate` via `edtech_apex_bridge_pkg.planner_generate_via_oci` |
| Page 40 | K-8 LXD Studio & Kid Question Bank | `POST /lxd/generate-from-thoughts`, `POST /lxd/autofix`, `POST /lxd/export-html` |
| Page 50 | OCI & GenAI Settings | Interactive Grid on `edtech_oci_config` (`OCI_MICROSERVICE_URL`, `OCI_OBJECT_BUCKET`, `DEFAULT_AI_MODE`) |

---

## 3. Autonomous Database ACL (Allow APEX to Call OCI Microservice)

Run as `ADMIN` in SQL Worksheet / SQLcl so `APEX_WEB_SERVICE` can reach your OCI Compute/Container Microservice:

```sql
BEGIN
    DBMS_NETWORK_ACL_ADMIN.APPEND_HOST_ACE(
        host       => '*',
        lower_port => 8080,
        upper_port => 8080,
        ace        => xs$ace_type(
            privilege_list => xs$name_list('http'),
            principal_name => 'APEX_240100', -- match your APEX schema (e.g. APEX_230200 or APEX_240100)
            principal_type => xs_acl.ptype_db
        )
    );
    COMMIT;
END;
/
```

---

## 4. Importing `f100_edtech_suite.sql`

- **Via APEX App Builder:** Workspace → **App Builder → Import** → Select `apex/f100_edtech_suite.sql`.
- **Via SQLcl:**
  ```bash
  sql admin/<password>@<adb_tns_alias>
  @database/install_all.sql
  @apex/f100_edtech_suite.sql
  ```
