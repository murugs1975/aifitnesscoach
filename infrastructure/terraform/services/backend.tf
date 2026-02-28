terraform {
  backend "gcs" {
    prefix = "terraform/services"
    # bucket is passed via: terraform init -backend-config="bucket=<PROJECT_ID>-terraform-state"
  }
}
