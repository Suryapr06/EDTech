# OCI + Oracle APEX Deployment Checklist

## Phase 1 — Provision OCI Infrastructure (Terraform)
1. Copy `oci_terraform/terraform.tfvars.example` to `oci_terraform/terraform.tfvars` and fill in your `tenancy_ocid`, `compartment_ocid`, `region`, `adb_admin_password`, and `ssh_public_key`.
2. Run:
   ```powershell
   .\scripts\deploy_oci.ps1 -PlanOnly
   .\scripts\deploy_oci.ps1
   ```
3. Note the Terraform outputs: `apex_workspace_url`, `ords_base_url`, `object_storage_namespace`, `object_storage_bucket`, and `microservice_public_ip`.

## Phase 2 — Install Autonomous Database Schema, PL/SQL & ORDS
1. Connect to your Autonomous Database via SQLcl or Database Actions (SQL Worksheet) as `ADMIN`.
2. Run:
   ```sql
   @database/install_all.sql
   ```
3. Update the runtime endpoint in `EDTECH_OCI_CONFIG`:
   ```sql
   BEGIN
       edtech_apex_bridge_pkg.set_config('OCI_MICROSERVICE_URL', 'http://<microservice_public_ip>:8080');
       edtech_apex_bridge_pkg.set_config('OCI_OBJECT_NAMESPACE', '<object_storage_namespace>');
       edtech_apex_bridge_pkg.set_config('OCI_OBJECT_BUCKET', '<object_storage_bucket>');
       COMMIT;
   END;
   /
   ```

## Phase 3 — Deploy OCI Python Microservice
1. Copy `oci_service/` to `/opt/edtech/oci_service` on the provisioned Compute VM (or build & push `oci_service/Dockerfile` to OCIR for OCI Container Instances).
2. Install dependencies & start service:
   ```bash
   pip3 install -r /opt/edtech/oci_service/requirements.txt
   sudo systemctl start edtech-oci.service
   curl http://127.0.0.1:8080/api/v1/health
   ```

## Phase 4 — Import & Wire Oracle APEX Application 100
1. Follow [apex/APEX_BUILD_GUIDE.md](apex/APEX_BUILD_GUIDE.md) to grant the ADB HTTP ACL, import `apex/f100_edtech_suite.sql`, and upload `apex/static_files/edtech_apex.css` and `apex/static_files/edtech_apex.js`.
2. Open **Application 100 — EdTech Curriculum Operations Suite** from your APEX Workspace and verify all 4 tools + OCI Settings page.
