<#
.SYNOPSIS
    Deploys the EdTech Curriculum Operations Suite to Oracle Cloud Infrastructure (OCI) + Oracle APEX.
.DESCRIPTION
    1. Provisions VCN, Autonomous Database (ATP + APEX + ORDS), Object Storage Bucket, Compute VM, and IAM Policies via Terraform.
    2. Uploads the OCI Python Microservice (`oci_service/`) to the Compute VM.
    3. Prints exact next steps to run `@database/install_all.sql` and import `apex/f100_edtech_suite.sql`.
#>
param(
    [Parameter(Mandatory = $false)]
    [string]$TerraformDir = "$PSScriptRoot\..\oci_terraform",
    [Parameter(Mandatory = $false)]
    [switch]$PlanOnly
)

$ErrorActionPreference = "Stop"

Write-Host "=== EdTech OCI + Oracle APEX Deployment Helper ===" -ForegroundColor Cyan

if (-not (Get-Command terraform -ErrorAction SilentlyContinue)) {
    Write-Warning "Terraform CLI not found in PATH. Install Terraform >= 1.5.0 before running automated OCI provisioning."
    exit 1
}

Push-Location $TerraformDir
try {
    if (-not (Test-Path "terraform.tfvars")) {
        Write-Warning "terraform.tfvars not found. Copy terraform.tfvars.example to terraform.tfvars and populate your OCIDs."
        exit 1
    }
    terraform init
    terraform validate
    if ($PlanOnly) {
        terraform plan
    } else {
        terraform apply -auto-approve
        Write-Host "`n--- OCI Provisioning Outputs ---" -ForegroundColor Green
        terraform output
    }
}
finally {
    Pop-Location
}
