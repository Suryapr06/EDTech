output "autonomous_db_id" {
  value = oci_database_autonomous_database.edtech_adb.id
}

output "apex_workspace_url" {
  value       = oci_database_autonomous_database.edtech_adb.apex_url
  description = "Oracle APEX Builder & Runtime URL on Autonomous Database"
}

output "ords_base_url" {
  value       = "${replace(oci_database_autonomous_database.edtech_adb.apex_url, "/apex", "")}/edtech/api/v1/"
  description = "ORDS REST API Base URL for EdTech Schema"
}

output "object_storage_namespace" {
  value = data.oci_objectstorage_namespace.ns.namespace
}

output "object_storage_bucket" {
  value = oci_objectstorage_bucket.edtech_vault.name
}

output "microservice_public_ip" {
  value = oci_core_instance.edtech_service_vm.public_ip
}

output "microservice_api_url" {
  value = "http://${oci_core_instance.edtech_service_vm.public_ip}:8080/api/v1/health"
}
