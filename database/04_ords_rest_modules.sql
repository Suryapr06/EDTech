-- ============================================================================
-- EdTech Curriculum Operations Suite - ORDS RESTful Services (/ords/edtech/api/v1/)
-- Enables Oracle APEX REST Data Sources & external OCI integrations
-- ============================================================================

BEGIN
    ords.enable_schema(
        p_enabled             => TRUE,
        p_schema              => USER,
        p_url_mapping_type    => 'BASE_PATH',
        p_url_mapping_pattern => 'edtech',
        p_auto_rest_auth      => FALSE
    );

    ords.define_module(
        p_module_name    => 'edtech.api.v1',
        p_base_path      => '/api/v1/',
        p_items_per_page => 50,
        p_status         => 'PUBLISHED',
        p_comments       => 'Unified ORDS REST API for the 4 EdTech Curriculum Operations tools'
    );

    -- 1. Health & Suite Dashboard
    ords.define_template(p_module_name => 'edtech.api.v1', p_pattern => 'health');
    ords.define_handler(
        p_module_name => 'edtech.api.v1',
        p_pattern     => 'health',
        p_method      => 'GET',
        p_source_type => 'json/collection',
        p_source      => 'SELECT ''ok'' AS status, ''oracle_adb_ords'' AS backend, d.* FROM edtech_suite_dashboard_v d'
    );

    -- 2. Packages Collection (Tool 1: 14-Agent Orchestrator)
    ords.define_template(p_module_name => 'edtech.api.v1', p_pattern => 'packages');
    ords.define_handler(
        p_module_name => 'edtech.api.v1',
        p_pattern     => 'packages',
        p_method      => 'GET',
        p_source_type => 'json/collection',
        p_source      => 'SELECT package_id, title, subject, grade_level, current_stage, workflow_status, revision_cycle, final_decision, updated_at FROM edtech_packages ORDER BY updated_at DESC'
    );

    -- 3. Single Package Detail
    ords.define_template(p_module_name => 'edtech.api.v1', p_pattern => 'packages/:id');
    ords.define_handler(
        p_module_name => 'edtech.api.v1',
        p_pattern     => 'packages/:id',
        p_method      => 'GET',
        p_source_type => 'json/item',
        p_source      => 'SELECT package_id, title, subject, grade_level, standards_json, target_horizon_yrs, current_stage, workflow_status, revision_cycle, final_decision, content_json, assets_json FROM edtech_packages WHERE package_id = :id'
    );

    -- 4. Studio Master Files (Tool 2: Content Studio & OCI Object Storage Vault)
    ords.define_template(p_module_name => 'edtech.api.v1', p_pattern => 'studio/master');
    ords.define_handler(
        p_module_name => 'edtech.api.v1',
        p_pattern     => 'studio/master',
        p_method      => 'GET',
        p_source_type => 'json/collection',
        p_source      => 'SELECT file_id, version_num, category_folder, file_name, object_key, sha256_hash, updated_at FROM edtech_studio_files WHERE is_master = ''Y'' ORDER BY category_folder, file_name'
    );

    -- 5. Country Math Planners (Tool 3)
    ords.define_template(p_module_name => 'edtech.api.v1', p_pattern => 'planners');
    ords.define_handler(
        p_module_name => 'edtech.api.v1',
        p_pattern     => 'planners',
        p_method      => 'GET',
        p_source_type => 'json/collection',
        p_source      => 'SELECT planner_id, context_topic, age_group, target_country, session_minutes, standard_code, butter_title, created_at FROM edtech_math_planners ORDER BY created_at DESC'
    );

    -- 6. K-8 LXD Units & Skill Graph (Tool 4)
    ords.define_template(p_module_name => 'edtech.api.v1', p_pattern => 'lxd/skills');
    ords.define_handler(
        p_module_name => 'edtech.api.v1',
        p_pattern     => 'lxd/skills',
        p_method      => 'GET',
        p_source_type => 'json/collection',
        p_source      => 'SELECT skill_id, skill_name, grade_num, domain, standard_code, prerequisites_json, typical_minutes, visual_type FROM edtech_lxd_skills ORDER BY grade_num, skill_id'
    );

    ords.define_template(p_module_name => 'edtech.api.v1', p_pattern => 'lxd/units');
    ords.define_handler(
        p_module_name => 'edtech.api.v1',
        p_pattern     => 'lxd/units',
        p_method      => 'GET',
        p_source_type => 'json/collection',
        p_source      => 'SELECT unit_id, title, grade_band, kid_theme, lxd_score, sequence_valid, updated_at FROM edtech_lxd_units ORDER BY updated_at DESC'
    );

    COMMIT;
END;
/
