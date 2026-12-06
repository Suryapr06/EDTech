prompt -- ============================================================================
prompt -- Oracle APEX Application 100 Export: EdTech Curriculum Operations Suite
prompt -- Compatible with Oracle APEX 23.2 / 24.1+ on OCI Autonomous Database
prompt -- Imports: App 100 + Pages 1, 10, 20, 30, 40, 50 + Navigation + Bridge Procs
prompt -- ============================================================================
set define off verify off feedback off
whenever sqlerror exit sql.sqlcode rollback
--------------------------------------------------------------------------------
begin
wwv_flow_imp.import_begin (
 p_version_yyyy_mm_dd=>'2024.05.31'
,p_release=>'24.1.0'
,p_default_workspace_id=>1000000000000
,p_default_application_id=>100
,p_default_id_offset=>0
,p_default_owner=>'ADMIN'
);
end;
/

prompt -- Creating Application 100: EdTech Curriculum Operations Suite...
begin
wwv_flow_imp.create_flow(
 p_id=>100
,p_name=>'EdTech Curriculum Operations Suite'
,p_alias=>'EDTECH-SUITE'
,p_page_view_logging=>'YES'
,p_default_page_template=>1
,p_home_link=>'f?p=&APP_ID.:1:&SESSION.'
,p_login_url=>'f?p=&APP_ID.:9999:&SESSION.'
,p_application_tab_set=>0
,p_owner=>'ADMIN'
,p_flow_language=>'en'
,p_flow_status=>'AVAILABLE_W_EDIT_LINK'
,p_exact_substitutions_only=>'Y'
,p_substitution_string_01=>'OCI_SERVICE_URL'
,p_substitution_value_01=>'http://localhost:8080'
);
end;
/

prompt -- Creating Navigation Menu List...
begin
wwv_flow_imp.create_list(
 p_id=>wwv_flow_imp.id(100100)
,p_name=>'Navigation Menu'
,p_list_status=>'PUBLIC'
);
wwv_flow_imp.create_list_item(
 p_id=>wwv_flow_imp.id(100101)
,p_list_item_display_sequence=>10
,p_list_item_link_text=>'Suite Command Center'
,p_list_item_link_target=>'f?p=&APP_ID.:1:&SESSION.'
,p_list_item_icon=>'fa-dashboard'
);
wwv_flow_imp.create_list_item(
 p_id=>wwv_flow_imp.id(100102)
,p_list_item_display_sequence=>20
,p_list_item_link_text=>'1. 14-Agent Orchestrator'
,p_list_item_link_target=>'f?p=&APP_ID.:10:&SESSION.'
,p_list_item_icon=>'fa-sitemap'
);
wwv_flow_imp.create_list_item(
 p_id=>wwv_flow_imp.id(100103)
,p_list_item_display_sequence=>30
,p_list_item_link_text=>'2. Content Studio & OCI Vault'
,p_list_item_link_target=>'f?p=&APP_ID.:20:&SESSION.'
,p_list_item_icon=>'fa-folder-open-o'
);
wwv_flow_imp.create_list_item(
 p_id=>wwv_flow_imp.id(100104)
,p_list_item_display_sequence=>40
,p_list_item_link_text=>'3. Math Planner Creator'
,p_list_item_link_target=>'f?p=&APP_ID.:30:&SESSION.'
,p_list_item_icon=>'fa-globe'
);
wwv_flow_imp.create_list_item(
 p_id=>wwv_flow_imp.id(100105)
,p_list_item_display_sequence=>50
,p_list_item_link_text=>'4. K-8 LXD Studio & Kid Bank'
,p_list_item_link_target=>'f?p=&APP_ID.:40:&SESSION.'
,p_list_item_icon=>'fa-graduation-cap'
);
wwv_flow_imp.create_list_item(
 p_id=>wwv_flow_imp.id(100106)
,p_list_item_display_sequence=>60
,p_list_item_link_text=>'OCI & GenAI Settings'
,p_list_item_link_target=>'f?p=&APP_ID.:50:&SESSION.'
,p_list_item_icon=>'fa-cloud'
);
end;
/

prompt -- Page 1: Suite Command Center...
begin
wwv_flow_imp_page.create_page(
 p_id=>1
,p_name=>'Suite Command Center'
,p_alias=>'HOME'
,p_step_title=>'EdTech Curriculum Operations Suite'
,p_autocomplete_on_off=>'OFF'
);
wwv_flow_imp_page.create_page_plug(
 p_id=>wwv_flow_imp.id(101001)
,p_plug_name=>'OCI + Oracle APEX Unified Curriculum Metrics'
,p_plug_display_sequence=>10
,p_plug_source=>q'~
SELECT
    total_packages,
    approved_packages,
    studio_versions,
    master_files,
    generated_planners,
    lxd_units,
    avg_lxd_score
FROM edtech_suite_dashboard_v
~'
,p_plug_query_options=>'DERIVED_REPORT_COLUMNS'
);
end;
/

prompt -- Page 10: Tool 1 - 14-Agent 5-Stage Orchestrator...
begin
wwv_flow_imp_page.create_page(
 p_id=>10
,p_name=>'14-Agent Quality Gate Orchestrator'
,p_alias=>'ORCHESTRATOR'
,p_step_title=>'14-Agent Orchestrator'
);
wwv_flow_imp_page.create_page_plug(
 p_id=>wwv_flow_imp.id(110001)
,p_plug_name=>'Curriculum Packages & 5-Stage Gate Status'
,p_plug_display_sequence=>10
,p_plug_source=>q'~
SELECT package_id, title, subject, grade_level, current_stage,
       workflow_status, revision_cycle, final_decision, updated_at
FROM edtech_packages
ORDER BY updated_at DESC
~'
);
wwv_flow_imp_page.create_page_item(
 p_id=>wwv_flow_imp.id(110010)
,p_name=>'P10_PACKAGE_ID'
,p_item_sequence=>10
,p_item_plug_id=>wwv_flow_imp.id(110001)
,p_prompt=>'Selected Package ID'
,p_display_as=>'NATIVE_TEXT_FIELD'
);
wwv_flow_imp_page.create_page_process(
 p_id=>wwv_flow_imp.id(110020)
,p_process_sequence=>10
,p_process_point=>'AFTER_SUBMIT'
,p_process_type=>'NATIVE_PLSQL'
,p_process_name=>'Run Full 14-Agent Pipeline via OCI'
,p_process_sql_clob=>q'~
DECLARE
    l_resp CLOB;
BEGIN
    l_resp := edtech_apex_bridge_pkg.run_pipeline_via_oci(
        p_package_id => :P10_PACKAGE_ID,
        p_mode       => edtech_apex_bridge_pkg.get_config('DEFAULT_AI_MODE', 'local')
    );
    apex_application.g_print_success_message := '14-Agent Pipeline executed for ' || :P10_PACKAGE_ID;
END;
~'
,p_process_when_button_id=>wwv_flow_imp.id(110030)
);
end;
/

prompt -- Page 20: Tool 2 - Content Studio & OCI Object Storage Vault...
begin
wwv_flow_imp_page.create_page(
 p_id=>20
,p_name=>'Content Studio & OCI Object Storage Vault'
,p_alias=>'CONTENT-STUDIO'
,p_step_title=>'Content Studio & OCI Vault'
);
wwv_flow_imp_page.create_page_plug(
 p_id=>wwv_flow_imp.id(120001)
,p_plug_name=>'Segregated Vault Files (01_lesson_plans .. 08_agent_reviews_and_audit & master/)'
,p_plug_display_sequence=>10
,p_plug_source=>q'~
SELECT version_num, category_folder, file_name, object_key, is_master, sha256_hash, updated_at
FROM edtech_studio_files
ORDER BY version_num DESC NULLS LAST, category_folder, file_name
~'
);
end;
/

prompt -- Page 30: Tool 3 - Country Math Planner Creator...
begin
wwv_flow_imp_page.create_page(
 p_id=>30
,p_name=>'Country Math Planner Creator'
,p_alias=>'MATH-PLANNER'
,p_step_title=>'Math Planner Creator'
);
wwv_flow_imp_page.create_page_plug(
 p_id=>wwv_flow_imp.id(130001)
,p_plug_name=>'Generated Country-Aligned & Butter-on-Top Math Planners'
,p_plug_display_sequence=>10
,p_plug_source=>q'~
SELECT planner_id, context_topic, target_country, age_group,
       session_minutes, standard_code, butter_title, engine_mode, created_at
FROM edtech_math_planners
ORDER BY created_at DESC
~'
);
end;
/

prompt -- Page 40: Tool 4 - K-8 Math Planner & LXD Studio + Kid Question Bank...
begin
wwv_flow_imp_page.create_page(
 p_id=>40
,p_name=>'K-8 Math Planner & LXD Studio'
,p_alias=>'LXD-STUDIO'
,p_step_title=>'K-8 LXD Studio & Kid Question Bank'
);
wwv_flow_imp_page.create_page_plug(
 p_id=>wwv_flow_imp.id(140001)
,p_plug_name=>'K-8 LXD Unit Blueprints & Interactive Question Bank'
,p_plug_display_sequence=>10
,p_plug_source=>q'~
SELECT unit_id, title, grade_band, kid_theme, lxd_score, sequence_valid, updated_at
FROM edtech_lxd_units
ORDER BY updated_at DESC
~'
);
end;
/

prompt -- Page 50: OCI & GenAI Configuration...
begin
wwv_flow_imp_page.create_page(
 p_id=>50
,p_name=>'OCI & Generative AI Configuration'
,p_alias=>'OCI-CONFIG'
,p_step_title=>'OCI & GenAI Settings'
);
wwv_flow_imp_page.create_page_plug(
 p_id=>50001
,p_plug_name=>'OCI Microservice, Object Storage & GenAI Parameters'
,p_plug_display_sequence=>10
,p_plug_source=>q'~
SELECT config_key, config_value, description, updated_at
FROM edtech_oci_config
ORDER BY config_key
~'
);
end;
/

begin
wwv_flow_imp.import_end(p_auto_install_sup_obj => true);
end;
/
commit;
