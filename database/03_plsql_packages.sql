-- ============================================================================
-- EdTech Curriculum Operations Suite - PL/SQL Bridge & Business Logic Package
-- Integrates Oracle Autonomous Database + APEX with OCI Python Microservice
-- ============================================================================

CREATE OR REPLACE PACKAGE edtech_apex_bridge_pkg AS
    -- Configuration helper
    FUNCTION get_config(p_key IN VARCHAR2, p_default IN VARCHAR2 DEFAULT NULL) RETURN VARCHAR2;
    PROCEDURE set_config(p_key IN VARCHAR2, p_value IN VARCHAR2);

    -- HTTP Bridge to OCI Python Microservice (uses APEX_WEB_SERVICE)
    FUNCTION call_oci_service(
        p_path        IN VARCHAR2,
        p_method      IN VARCHAR2 DEFAULT 'GET',
        p_body_clob   IN CLOB DEFAULT NULL
    ) RETURN CLOB;

    -- Tool 1: 14-Agent Orchestrator
    PROCEDURE sync_package_from_oci(p_package_id IN VARCHAR2);
    FUNCTION run_stage_via_oci(
        p_package_id IN VARCHAR2,
        p_stage_id   IN VARCHAR2,
        p_mode       IN VARCHAR2 DEFAULT 'local'
    ) RETURN CLOB;
    FUNCTION run_pipeline_via_oci(
        p_package_id IN VARCHAR2,
        p_mode       IN VARCHAR2 DEFAULT 'local'
    ) RETURN CLOB;
    PROCEDURE start_revision_cycle(p_package_id IN VARCHAR2);

    -- Tool 2: Content Studio & OCI Object Storage Vault
    FUNCTION studio_generate_via_oci(p_request_json IN CLOB) RETURN CLOB;
    PROCEDURE studio_promote_master(p_workspace_key IN VARCHAR2, p_version_num IN NUMBER);

    -- Tool 3: Country Math Planner Creator
    FUNCTION planner_generate_via_oci(p_request_json IN CLOB) RETURN CLOB;

    -- Tool 4: K-8 Math Planner & LXD Studio
    FUNCTION lxd_generate_from_thoughts(p_request_json IN CLOB) RETURN CLOB;
    FUNCTION lxd_autofix_unit(p_unit_id IN VARCHAR2) RETURN CLOB;
    FUNCTION lxd_export_html(p_unit_id IN VARCHAR2) RETURN CLOB;
END edtech_apex_bridge_pkg;
/

CREATE OR REPLACE PACKAGE BODY edtech_apex_bridge_pkg AS

    FUNCTION get_config(p_key IN VARCHAR2, p_default IN VARCHAR2 DEFAULT NULL) RETURN VARCHAR2 IS
        l_val VARCHAR2(4000);
    BEGIN
        SELECT config_value INTO l_val
        FROM edtech_oci_config
        WHERE config_key = p_key;
        RETURN NVL(l_val, p_default);
    EXCEPTION
        WHEN NO_DATA_FOUND THEN
            RETURN p_default;
    END get_config;

    PROCEDURE set_config(p_key IN VARCHAR2, p_value IN VARCHAR2) IS
    BEGIN
        MERGE INTO edtech_oci_config t
        USING (SELECT p_key AS k, p_value AS v FROM dual) s
        ON (t.config_key = s.k)
        WHEN MATCHED THEN
            UPDATE SET t.config_value = s.v, t.updated_at = SYSTIMESTAMP
        WHEN NOT MATCHED THEN
            INSERT (config_key, config_value) VALUES (s.k, s.v);
    END set_config;

    FUNCTION call_oci_service(
        p_path        IN VARCHAR2,
        p_method      IN VARCHAR2 DEFAULT 'GET',
        p_body_clob   IN CLOB DEFAULT NULL
    ) RETURN CLOB IS
        l_base_url VARCHAR2(1000);
        l_url      VARCHAR2(2000);
        l_resp     CLOB;
    BEGIN
        l_base_url := RTRIM(get_config('OCI_MICROSERVICE_URL', 'http://localhost:8080'), '/');
        l_url := l_base_url || p_path;

        apex_web_service.g_request_headers.DELETE;
        apex_web_service.g_request_headers(1).name  := 'Content-Type';
        apex_web_service.g_request_headers(1).value := 'application/json';
        apex_web_service.g_request_headers(2).name  := 'Accept';
        apex_web_service.g_request_headers(2).value := 'application/json';

        l_resp := apex_web_service.make_rest_request(
            p_url         => l_url,
            p_http_method => UPPER(p_method),
            p_body        => p_body_clob
        );
        RETURN l_resp;
    END call_oci_service;

    PROCEDURE sync_package_from_oci(p_package_id IN VARCHAR2) IS
        l_json CLOB;
        l_obj  JSON_OBJECT_T;
        l_pkg  JSON_OBJECT_T;
    BEGIN
        l_json := call_oci_service('/api/v1/orchestrator/packages/' || p_package_id, 'GET');
        l_obj := JSON_OBJECT_T.parse(l_json);
        l_pkg := l_obj.get_object('package');

        MERGE INTO edtech_packages t
        USING (SELECT p_package_id AS id FROM dual) s
        ON (t.package_id = s.id)
        WHEN MATCHED THEN
            UPDATE SET
                t.current_stage   = l_pkg.get_string('currentStage'),
                t.workflow_status = l_pkg.get_string('workflowStatus'),
                t.revision_cycle  = l_pkg.get_number('revisionCycle'),
                t.final_decision  = l_pkg.get_string('finalDecision'),
                t.updated_at      = SYSTIMESTAMP;
    END sync_package_from_oci;

    FUNCTION run_stage_via_oci(
        p_package_id IN VARCHAR2,
        p_stage_id   IN VARCHAR2,
        p_mode       IN VARCHAR2 DEFAULT 'local'
    ) RETURN CLOB IS
        l_req  JSON_OBJECT_T := JSON_OBJECT_T();
        l_resp CLOB;
    BEGIN
        l_req.put('stageId', p_stage_id);
        l_req.put('mode', p_mode);
        l_resp := call_oci_service('/api/v1/orchestrator/packages/' || p_package_id || '/run-stage', 'POST', l_req.to_clob);
        sync_package_from_oci(p_package_id);
        RETURN l_resp;
    END run_stage_via_oci;

    FUNCTION run_pipeline_via_oci(
        p_package_id IN VARCHAR2,
        p_mode       IN VARCHAR2 DEFAULT 'local'
    ) RETURN CLOB IS
        l_req  JSON_OBJECT_T := JSON_OBJECT_T();
        l_resp CLOB;
    BEGIN
        l_req.put('mode', p_mode);
        l_resp := call_oci_service('/api/v1/orchestrator/packages/' || p_package_id || '/run-pipeline', 'POST', l_req.to_clob);
        sync_package_from_oci(p_package_id);
        RETURN l_resp;
    END run_pipeline_via_oci;

    PROCEDURE start_revision_cycle(p_package_id IN VARCHAR2) IS
        l_max NUMBER := 5;
        l_cur NUMBER;
    BEGIN
        SELECT revision_cycle INTO l_cur FROM edtech_packages WHERE package_id = p_package_id FOR UPDATE;
        IF l_cur >= l_max THEN
            RAISE_APPLICATION_ERROR(-20010, 'Maximum revision cycles (' || l_max || ') reached for ' || p_package_id);
        END IF;

        UPDATE edtech_packages
        SET revision_cycle = l_cur + 1,
            current_stage = 'planning',
            workflow_status = 'Revision In Progress',
            final_decision = NULL,
            updated_at = SYSTIMESTAMP
        WHERE package_id = p_package_id;

        INSERT INTO edtech_audit_logs (package_id, revision_cycle, actor, event_type, detail_json)
        VALUES (
            p_package_id,
            l_cur + 1,
            'masterOrchestrator',
            'REVISION_CYCLE_STARTED',
            '{"previousCycle":' || l_cur || ',"nextCycle":' || (l_cur + 1) || '}'
        );
    END start_revision_cycle;

    FUNCTION studio_generate_via_oci(p_request_json IN CLOB) RETURN CLOB IS
    BEGIN
        RETURN call_oci_service('/api/v1/studio/generate', 'POST', p_request_json);
    END studio_generate_via_oci;

    PROCEDURE studio_promote_master(p_workspace_key IN VARCHAR2, p_version_num IN NUMBER) IS
    BEGIN
        UPDATE edtech_studio_versions
        SET is_master = CASE WHEN version_num = p_version_num THEN 'Y' ELSE 'N' END
        WHERE workspace_key = p_workspace_key;

        UPDATE edtech_studio_files
        SET is_master = CASE WHEN version_num = p_version_num THEN 'Y' ELSE 'N' END
        WHERE workspace_key = p_workspace_key;
    END studio_promote_master;

    FUNCTION planner_generate_via_oci(p_request_json IN CLOB) RETURN CLOB IS
    BEGIN
        RETURN call_oci_service('/api/v1/planner/generate', 'POST', p_request_json);
    END planner_generate_via_oci;

    FUNCTION lxd_generate_from_thoughts(p_request_json IN CLOB) RETURN CLOB IS
    BEGIN
        RETURN call_oci_service('/api/v1/lxd/generate-from-thoughts', 'POST', p_request_json);
    END lxd_generate_from_thoughts;

    FUNCTION lxd_autofix_unit(p_unit_id IN VARCHAR2) RETURN CLOB IS
        l_payload CLOB;
        l_req     JSON_OBJECT_T := JSON_OBJECT_T();
    BEGIN
        SELECT payload_json INTO l_payload FROM edtech_lxd_units WHERE unit_id = p_unit_id;
        l_req.put('unit', JSON_OBJECT_T.parse(l_payload));
        RETURN call_oci_service('/api/v1/lxd/autofix', 'POST', l_req.to_clob);
    END lxd_autofix_unit;

    FUNCTION lxd_export_html(p_unit_id IN VARCHAR2) RETURN CLOB IS
        l_payload CLOB;
        l_req     JSON_OBJECT_T := JSON_OBJECT_T();
    BEGIN
        SELECT payload_json INTO l_payload FROM edtech_lxd_units WHERE unit_id = p_unit_id;
        l_req.put('unit', JSON_OBJECT_T.parse(l_payload));
        RETURN call_oci_service('/api/v1/lxd/export-html', 'POST', l_req.to_clob);
    END lxd_export_html;

END edtech_apex_bridge_pkg;
/
