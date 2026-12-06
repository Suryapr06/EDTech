variable "tenancy_ocid" {
  type        = string
  description = "OCI Tenancy OCID"
}

variable "compartment_ocid" {
  type        = string
  description = "OCI Compartment OCID where EdTech resources will be created"
}

variable "region" {
  type        = string
  description = "OCI Region (e.g., us-ashburn-1, us-chicago-1, ap-hyderabad-1)"
  default     = "us-chicago-1"
}

variable "project_prefix" {
  type    = string
  default = "edtech-apex"
}

variable "adb_admin_password" {
  type        = string
  sensitive   = true
  description = "Oracle Autonomous Database ADMIN password (12-30 chars, upper/lower/digit)"
}

variable "adb_is_free_tier" {
  type        = bool
  default     = true
  description = "Set true for OCI Always Free Autonomous Database + APEX"
}

variable "compute_shape" {
  type    = string
  default = "VM.Standard.E2.1.Micro"
}

variable "ssh_public_key" {
  type        = string
  description = "SSH public key for the OCI Compute microservice VM"
}

variable "availability_domain_index" {
  type    = number
  default = 0
}
