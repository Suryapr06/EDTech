-- ============================================================================
-- EdTech Curriculum Operations Suite - Oracle Autonomous Database Schema
-- Target: Oracle Autonomous Database (ATP / AJD 19c / 23ai) + Oracle APEX
-- ============================================================================

-- 1. Runtime OCI Integration Config
CREATE TABLE edtech_oci_config (
    config_key      VARCHAR2(100) PRIMARY KEY,
    config_value    VARCHAR2(4000),
    is_secret       CHAR(1) DEFAULT 'N' CHECK (is_secret IN ('Y', 'N')),
    description     VARCHAR2(500),
    updated_at      TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL
);

-- 2. Canonical 14-Agent Spec & Workflow Rules
CREATE TABLE edtech_agent_spec (
    spec_id         VARCHAR2(50) PRIMARY KEY,
    spec_json       CLOB NOT NULL CHECK (spec_json IS JSON),
    updated_at      TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL
);

-- 3. Tool 1: Curriculum Packages (14-Agent Orchestrator)
CREATE TABLE edtech_packages (
    package_id          VARCHAR2(80) PRIMARY KEY,
    title               VARCHAR2(300) NOT NULL,
    subject             VARCHAR2(150) NOT NULL,
    grade_level         VARCHAR2(100) NOT NULL,
    standards_json      CLOB NOT NULL CHECK (standards_json IS JSON),
    target_horizon_yrs  NUMBER(2) DEFAULT 3 NOT NULL,
    current_stage       VARCHAR2(50) DEFAULT 'planning' NOT NULL,
    workflow_status     VARCHAR2(60) DEFAULT 'Not Started' NOT NULL,
    revision_cycle      NUMBER(4) DEFAULT 1 NOT NULL,
    final_decision      VARCHAR2(50),
    content_json        CLOB NOT NULL CHECK (content_json IS JSON),
    assets_json         CLOB NOT NULL CHECK (assets_json IS JSON),
    created_at          TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL,
    updated_at          TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL
);

CREATE INDEX idx_edtech_pkg_status ON edtech_packages (workflow_status, current_stage);

-- 4. Tool 1: Agent Reviews
CREATE TABLE edtech_reviews (
    review_id           RAW(16) DEFAULT SYS_GUID() PRIMARY KEY,
    package_id          VARCHAR2(80) NOT NULL REFERENCES edtech_packages(package_id) ON DELETE CASCADE,
    revision_cycle      NUMBER(4) NOT NULL,
    stage_id            VARCHAR2(50) NOT NULL,
    agent_id            VARCHAR2(60) NOT NULL,
    status              VARCHAR2(30) NOT NULL CHECK (status IN ('Pass', 'Conditional Pass', 'Fail')),
    confidence_score    NUMBER(5,2) NOT NULL CHECK (confidence_score BETWEEN 0 AND 100),
    critical_issues_json CLOB NOT NULL CHECK (critical_issues_json IS JSON),
    major_issues_json   CLOB NOT NULL CHECK (major_issues_json IS JSON),
    minor_issues_json   CLOB NOT NULL CHECK (minor_issues_json IS JSON),
    evidence_json       CLOB NOT NULL CHECK (evidence_json IS JSON),
    recommendations_json CLOB NOT NULL CHECK (recommendations_json IS JSON),
    next_action         VARCHAR2(1000) NOT NULL,
    final_decision      VARCHAR2(50),
    reasoning_json      CLOB NOT NULL CHECK (reasoning_json IS JSON),
    source_mode         VARCHAR2(40) DEFAULT 'deterministic' NOT NULL,
    created_at          TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL,
    CONSTRAINT uq_edtech_rev_pkg_cyc_agent UNIQUE (package_id, revision_cycle, agent_id)
);

-- 5. Tool 1: Task Assignments
CREATE TABLE edtech_assignments (
    assignment_id       RAW(16) DEFAULT SYS_GUID() PRIMARY KEY,
    package_id          VARCHAR2(80) NOT NULL REFERENCES edtech_packages(package_id) ON DELETE CASCADE,
    revision_cycle      NUMBER(4) NOT NULL,
    stage_id            VARCHAR2(50) NOT NULL,
    agent_id            VARCHAR2(60) NOT NULL,
    assignment_status   VARCHAR2(40) NOT NULL,
    assigned_by         VARCHAR2(60) DEFAULT 'masterOrchestrator' NOT NULL,
    notes               VARCHAR2(1000),
    updated_at          TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL,
    CONSTRAINT uq_edtech_assign UNIQUE (package_id, revision_cycle, stage_id, agent_id)
);

-- 6. Tool 1: Escalations
CREATE TABLE edtech_escalations (
    escalation_id       RAW(16) DEFAULT SYS_GUID() PRIMARY KEY,
    package_id          VARCHAR2(80) NOT NULL REFERENCES edtech_packages(package_id) ON DELETE CASCADE,
    revision_cycle      NUMBER(4) NOT NULL,
    stage_id            VARCHAR2(50) NOT NULL,
    reason              VARCHAR2(2000) NOT NULL,
    severity            VARCHAR2(30) DEFAULT 'High' NOT NULL,
    resolved_flag       CHAR(1) DEFAULT 'N' CHECK (resolved_flag IN ('Y', 'N')),
    created_at          TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL
);

-- 7. Tool 1: Immutable Audit Logs
CREATE TABLE edtech_audit_logs (
    log_id              NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    package_id          VARCHAR2(80) NOT NULL REFERENCES edtech_packages(package_id) ON DELETE CASCADE,
    revision_cycle      NUMBER(4) NOT NULL,
    actor               VARCHAR2(80) NOT NULL,
    event_type          VARCHAR2(80) NOT NULL,
    detail_json         CLOB NOT NULL CHECK (detail_json IS JSON),
    created_at          TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL
);

CREATE INDEX idx_edtech_audit_pkg ON edtech_audit_logs (package_id, log_id DESC);

-- 8. Tool 2: Content Studio Versions (OCI Object Storage Vault + Versioning)
CREATE TABLE edtech_studio_versions (
    version_id          RAW(16) DEFAULT SYS_GUID() PRIMARY KEY,
    version_num         NUMBER(6) NOT NULL,
    workspace_key       VARCHAR2(120) DEFAULT 'default-oci-vault' NOT NULL,
    package_title       VARCHAR2(300) NOT NULL,
    slug                VARCHAR2(180) NOT NULL,
    oci_bucket          VARCHAR2(200),
    oci_prefix          VARCHAR2(300),
    gate_decision       VARCHAR2(50),
    gate_confidence     NUMBER(5,2),
    is_master           CHAR(1) DEFAULT 'N' CHECK (is_master IN ('Y', 'N')),
    manifest_json       CLOB NOT NULL CHECK (manifest_json IS JSON),
    created_at          TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL,
    CONSTRAINT uq_edtech_studio_ver UNIQUE (workspace_key, version_num)
);

-- 9. Tool 2: Segregated Files (01_lesson_plans .. 08_agent_reviews_and_audit, versions, master)
CREATE TABLE edtech_studio_files (
    file_id             RAW(16) DEFAULT SYS_GUID() PRIMARY KEY,
    workspace_key       VARCHAR2(120) DEFAULT 'default-oci-vault' NOT NULL,
    version_num         NUMBER(6),
    category_folder     VARCHAR2(80) NOT NULL,
    file_name           VARCHAR2(255) NOT NULL,
    object_key          VARCHAR2(500) NOT NULL,
    content_clob        CLOB,
    sha256_hash         VARCHAR2(64),
    classification_rsn  VARCHAR2(500),
    is_master           CHAR(1) DEFAULT 'N' CHECK (is_master IN ('Y', 'N')),
    updated_at          TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL
);

CREATE INDEX idx_edtech_studio_cat ON edtech_studio_files (workspace_key, category_folder, is_master);

-- 10. Tool 3: Country-Aligned Mathematics Planners
CREATE TABLE edtech_math_planners (
    planner_id          VARCHAR2(80) PRIMARY KEY,
    context_topic       VARCHAR2(400) NOT NULL,
    age_group           VARCHAR2(20) NOT NULL,
    target_country      VARCHAR2(80) NOT NULL,
    session_minutes     NUMBER(4) DEFAULT 60 NOT NULL,
    standard_code       VARCHAR2(200) NOT NULL,
    butter_title        VARCHAR2(300) NOT NULL,
    engine_mode         VARCHAR2(40) DEFAULT 'local' NOT NULL,
    planner_json        CLOB NOT NULL CHECK (planner_json IS JSON),
    linked_package_id   VARCHAR2(80),
    created_at          TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL
);

-- 11. Tool 4: K-8 Math Skill Dependency Graph
CREATE TABLE edtech_lxd_skills (
    skill_id            VARCHAR2(60) PRIMARY KEY,
    skill_name          VARCHAR2(200) NOT NULL,
    grade_num           NUMBER(2) NOT NULL,
    domain              VARCHAR2(80) NOT NULL,
    standard_code       VARCHAR2(100) NOT NULL,
    prerequisites_json  CLOB NOT NULL CHECK (prerequisites_json IS JSON),
    typical_minutes     NUMBER(3) DEFAULT 45 NOT NULL,
    visual_type         VARCHAR2(50) NOT NULL,
    payload_json        CLOB NOT NULL CHECK (payload_json IS JSON)
);

-- 12. Tool 4: K-8 Math Planner & LXD Studio Units
CREATE TABLE edtech_lxd_units (
    unit_id             VARCHAR2(80) PRIMARY KEY,
    title               VARCHAR2(300) NOT NULL,
    grade_band          VARCHAR2(60) NOT NULL,
    kid_theme           VARCHAR2(80) DEFAULT 'Bakery & Recipe Lab' NOT NULL,
    planner_thoughts    CLOB,
    lxd_score           NUMBER(3) DEFAULT 0 NOT NULL,
    sequence_valid      CHAR(1) DEFAULT 'Y' CHECK (sequence_valid IN ('Y', 'N')),
    payload_json        CLOB NOT NULL CHECK (payload_json IS JSON),
    analysis_json       CLOB NOT NULL CHECK (analysis_json IS JSON),
    exported_html_clob  CLOB,
    updated_at          TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL
);

-- 13. Convenience Dashboard View for APEX Home Page
CREATE OR REPLACE VIEW edtech_suite_dashboard_v AS
SELECT
    (SELECT COUNT(*) FROM edtech_packages) AS total_packages,
    (SELECT COUNT(*) FROM edtech_packages WHERE final_decision = 'Approved') AS approved_packages,
    (SELECT COUNT(*) FROM edtech_studio_versions) AS studio_versions,
    (SELECT COUNT(*) FROM edtech_studio_files WHERE is_master = 'Y') AS master_files,
    (SELECT COUNT(*) FROM edtech_math_planners) AS generated_planners,
    (SELECT COUNT(*) FROM edtech_lxd_units) AS lxd_units,
    (SELECT ROUND(NVL(AVG(lxd_score), 0), 1) FROM edtech_lxd_units) AS avg_lxd_score
FROM dual;
