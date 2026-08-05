# Non-secret operational configuration - committed to git on purpose so
# both local dev and CI/CD load identical values automatically (Terraform
# auto-loads any *.auto.tfvars file, no -var-file flag needed).
#
# This file must NEVER contain real secrets. If a real OAuth client secret
# is ever added, move it to terraform.tfvars (gitignored) or a GitHub
# Actions secret passed as TF_VAR_<name> instead.
#
# Root cause this fixes: terraform.tfvars is gitignored, so a CI checkout
# had none of these values, github_repository fell back to its "" default,
# and Terraform concluded the GitHub OIDC role/provider shouldn't exist -
# and destroyed them mid-run, using the very credentials that role granted.

aws_region   = "us-east-1"
environment  = "dev"
project_name = "saas-platform"

tenants = ["coffee-corner", "tech-haven", "pet-paradise"]

cognito_admin_email = "daveyous07@gmail.com"

lambda_timeout = 30
lambda_memory  = 512

github_repository = "daveyous07/saas-platform-poc"
github_branch     = "master"

rds_instance_class    = "db.t3.micro"
rds_allocated_storage = 20
rds_db_name           = "saasdb"
rds_master_username   = "postgres"

cost_center = "engineering"
owner_email = "daveyous07@gmail.com"
