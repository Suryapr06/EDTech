-- ============================================================================
-- Master Installer for Oracle Autonomous Database / SQLcl
-- Usage: sql admin/<password>@<adb_tns_alias> @install_all.sql
-- ============================================================================

SET DEFINE OFF
PROMPT Installing EdTech Curriculum Operations Suite Schema...
@@01_schema.sql

PROMPT Seeding Agent Spec, Sample Packages, and K-8 Math Skill Graph...
@@02_seed_data.sql

PROMPT Compiling PL/SQL OCI & APEX Bridge Package...
@@03_plsql_packages.sql

PROMPT Registering ORDS RESTful Services (/ords/edtech/api/v1/)...
@@04_ords_rest_modules.sql

PROMPT EdTech Autonomous Database Installation Complete!
