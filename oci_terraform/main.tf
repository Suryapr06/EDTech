terraform {
  required_version = ">= 1.5.0"
  required_providers {
    oci = {
      source  = "oracle/oci"
      version = ">= 5.30.0"
    }
  }
}

provider "oci" {
  tenancy_ocid = var.tenancy_ocid
  region       = var.region
}

data "oci_identity_availability_domains" "ads" {
  compartment_id = var.tenancy_ocid
}

data "oci_objectstorage_namespace" "ns" {
  compartment_id = var.compartment_ocid
}

data "oci_core_images" "ol8" {
  compartment_id           = var.compartment_ocid
  operating_system         = "Oracle Linux"
  operating_system_version = "8"
  shape                    = var.compute_shape
  sort_by                  = "TIMECREATED"
  sort_order               = "DESC"
}

# 1. Networking (VCN + Internet Gateway + Public Subnet for Compute + ORDS)
resource "oci_core_vcn" "edtech_vcn" {
  compartment_id = var.compartment_ocid
  cidr_block     = "10.20.0.0/16"
  display_name   = "${var.project_prefix}-vcn"
  dns_label      = "edtechvcn"
}

resource "oci_core_internet_gateway" "edtech_igw" {
  compartment_id = var.compartment_ocid
  vcn_id         = oci_core_vcn.edtech_vcn.id
  display_name   = "${var.project_prefix}-igw"
  enabled        = true
}

resource "oci_core_route_table" "edtech_rt" {
  compartment_id = var.compartment_ocid
  vcn_id         = oci_core_vcn.edtech_vcn.id
  display_name   = "${var.project_prefix}-rt"

  route_rules {
    destination       = "0.0.0.0/0"
    destination_type  = "CIDR_BLOCK"
    network_entity_id = oci_core_internet_gateway.edtech_igw.id
  }
}

resource "oci_core_security_list" "edtech_sl" {
  compartment_id = var.compartment_ocid
  vcn_id         = oci_core_vcn.edtech_vcn.id
  display_name   = "${var.project_prefix}-sl"

  egress_security_rules {
    destination = "0.0.0.0/0"
    protocol    = "all"
  }

  ingress_security_rules {
    protocol = "6"
    source   = "0.0.0.0/0"
    tcp_options {
      min = 8080
      max = 8080
    }
  }

  ingress_security_rules {
    protocol = "6"
    source   = "0.0.0.0/0"
    tcp_options {
      min = 443
      max = 443
    }
  }

  ingress_security_rules {
    protocol = "6"
    source   = "0.0.0.0/0"
    tcp_options {
      min = 22
      max = 22
    }
  }
}

resource "oci_core_subnet" "edtech_subnet" {
  compartment_id    = var.compartment_ocid
  vcn_id            = oci_core_vcn.edtech_vcn.id
  cidr_block        = "10.20.1.0/24"
  display_name      = "${var.project_prefix}-subnet"
  dns_label         = "edtechsub"
  route_table_id    = oci_core_route_table.edtech_rt.id
  security_list_ids = [oci_core_security_list.edtech_sl.id]
}

# 2. Oracle Autonomous Database (Includes Built-in Oracle APEX + ORDS)
resource "oci_database_autonomous_database" "edtech_adb" {
  compartment_id           = var.compartment_ocid
  db_name                  = "EDTECHADB"
  display_name             = "${var.project_prefix}-adb"
  admin_password           = var.adb_admin_password
  db_workload              = "OLTP"
  is_free_tier             = var.adb_is_free_tier
  cpu_core_count           = var.adb_is_free_tier ? 1 : 2
  data_storage_size_in_tbs = 1
  db_version               = "19c"
  is_mtls_connection_required = false
}

# 3. OCI Object Storage Vault Bucket (01_lesson_plans..08_agent_reviews_and_audit, versions, master)
resource "oci_objectstorage_bucket" "edtech_vault" {
  compartment_id = var.compartment_ocid
  namespace      = data.oci_objectstorage_namespace.ns.namespace
  name           = "${var.project_prefix}-curriculum-vault"
  access_type    = "NoPublicAccess"
  versioning     = "Enabled"
}

# 4. OCI Compute Instance for Python Microservice
resource "oci_core_instance" "edtech_service_vm" {
  availability_domain = data.oci_identity_availability_domains.ads.availability_domains[var.availability_domain_index].name
  compartment_id      = var.compartment_ocid
  display_name        = "${var.project_prefix}-microservice-vm"
  shape               = var.compute_shape

  source_details {
    source_type = "image"
    source_id   = data.oci_core_images.ol8.images[0].id
  }

  create_vnic_details {
    subnet_id        = oci_core_subnet.edtech_subnet.id
    assign_public_ip = true
  }

  metadata = {
    ssh_authorized_keys = var.ssh_public_key
    user_data = base64encode(templatefile("${path.module}/cloud-init.yaml", {
      oci_namespace    = data.oci_objectstorage_namespace.ns.namespace
      oci_bucket       = oci_objectstorage_bucket.edtech_vault.name
      oci_compartment  = var.compartment_ocid
      oci_region       = var.region
    }))
  }
}

# 5. IAM Dynamic Group & Policies for Instance Principal -> Object Storage + OCI GenAI
resource "oci_identity_dynamic_group" "edtech_vm_dg" {
  compartment_id = var.tenancy_ocid
  name           = "${var.project_prefix}-vm-dg"
  description    = "Dynamic group for EdTech OCI Microservice VM"
  matching_rule  = "ANY {instance.id = '${oci_core_instance.edtech_service_vm.id}'}"
}

resource "oci_identity_policy" "edtech_vm_policy" {
  compartment_id = var.compartment_ocid
  name           = "${var.project_prefix}-vm-policy"
  description    = "Allow EdTech Microservice VM to access Object Storage Vault and OCI Generative AI"
  statements = [
    "Allow dynamic-group ${oci_identity_dynamic_group.edtech_vm_dg.name} to manage objects in compartment id ${var.compartment_ocid} where target.bucket.name='${oci_objectstorage_bucket.edtech_vault.name}'",
    "Allow dynamic-group ${oci_identity_dynamic_group.edtech_vm_dg.name} to use generative-ai-family in compartment id ${var.compartment_ocid}"
  ]
}
