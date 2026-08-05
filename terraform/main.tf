# Root Module - Orchestrates all infrastructure modules

# ============================================================================
# IAM Module - AWS Identity and Access Management
# ============================================================================
# Creates:
# - Lambda execution role
# - GitHub Actions deployment role (with OIDC)
# - RDS IAM role for database auth
# - Policies for each service

module "iam" {
  source = "./modules/iam"

  project_name      = var.project_name
  environment       = var.environment
  github_repository = var.github_repository
  github_branch     = var.github_branch
  aws_account_id    = data.aws_caller_identity.current.account_id
  aws_region        = var.aws_region

  # These will be passed to IAM policies
  dynamodb_table_names = module.dynamodb.table_names
  s3_bucket_name       = module.s3.bucket_name
  rds_instance_id      = module.rds.instance_id
}

# ============================================================================
# Cognito Module - Authentication and User Management
# ============================================================================
# Creates:
# - Cognito User Pool
# - User Pool Client
# - OIDC Identity Providers (Google, GitHub, Microsoft)
# - Custom attributes (tenant_id, role, store_name)

module "cognito" {
  source = "./modules/cognito"

  project_name = var.project_name
  environment  = var.environment
  aws_region   = var.aws_region
  admin_email  = var.cognito_admin_email

  # OIDC Provider Credentials (only if provided)
  google_client_id        = var.google_oauth_client_id
  google_client_secret    = var.google_oauth_client_secret
  github_client_id        = var.github_oauth_client_id
  github_client_secret    = var.github_oauth_client_secret
  microsoft_client_id     = var.microsoft_oauth_client_id
  microsoft_client_secret = var.microsoft_oauth_client_secret
}

# ============================================================================
# DynamoDB Module - NoSQL Database for Fast Data Access
# ============================================================================
# Creates:
# - Products table (PK: tenant_id, SK: product_id)
# - Inventory table (PK: tenant_id, SK: product_id)
# - WebhookEvents table (PK: tenant_id, SK: event_id)
# - TenantConfig table (PK: tenant_id)
# - FeatureFlags table (PK: tenant_id, SK: flag_name)

module "dynamodb" {
  source = "./modules/dynamodb"

  project_name = var.project_name
  environment  = var.environment
  tenants      = var.tenants
}

# ============================================================================
# S3 Module - Object Storage for Images and Files
# ============================================================================
# Creates:
# - Private S3 bucket
# - Encryption enabled
# - Public access blocked
# - Tenant folder structure (tenants/{tenant-id}/)

module "s3" {
  source = "./modules/s3"

  project_name   = var.project_name
  environment    = var.environment
  aws_account_id = data.aws_caller_identity.current.account_id
  aws_region     = var.aws_region
  tenants        = var.tenants
}

# ============================================================================
# RDS Module - Relational Database for Transactional Data
# ============================================================================
# Creates:
# - RDS PostgreSQL instance (db.t3.micro - free tier)
# - Security group (private subnet)
# - Parameter group (PostgreSQL 15)
# - Database, user, and initial schema

module "rds" {
  source = "./modules/rds"

  project_name          = var.project_name
  environment           = var.environment
  aws_region            = var.aws_region
  instance_class        = var.rds_instance_class
  allocated_storage     = var.rds_allocated_storage
  database_name         = var.rds_db_name
  master_username       = var.rds_master_username
  lambda_execution_role = module.iam.lambda_execution_role_arn
}

# ============================================================================
# CloudWatch Module - Logging and Monitoring
# ============================================================================
# Creates:
# - CloudWatch Log Groups for Lambda functions
# - Metric filters for error tracking
# - Log retention policies (7 days for cost optimization)

module "cloudwatch" {
  source = "./modules/cloudwatch"

  project_name       = var.project_name
  environment        = var.environment
  log_retention_days = 7 # Free tier: 5GB retention, 7 days is good
}

# ============================================================================
# ECR Module - Container Registry for the Lambda Image
# ============================================================================

module "ecr" {
  source = "./modules/ecr"

  project_name = var.project_name
  environment  = var.environment
}

# ============================================================================
# Lambda + API Gateway Module - Deploys the FastAPI Application
# ============================================================================
# Creates:
# - Lambda function running the FastAPI app as a container image (via Mangum)
# - HTTP API Gateway with proxy integration
# - CloudWatch log groups for API and Lambda
#
# Note: Lambda runs OUTSIDE any VPC. This means it can reach Cognito,
# DynamoDB, S3, and Secrets Manager (all public AWS endpoints) at zero
# extra cost, but it CANNOT reach RDS (which lives in a private VPC).
# That's acceptable today because no order/payment routes are registered
# in the app yet. Wiring RDS connectivity (NAT Gateway or VPC endpoints)
# is a follow-up once order routes are built.

module "lambda_api" {
  source = "./modules/lambda_api"

  project_name = var.project_name
  environment  = var.environment
  aws_region   = var.aws_region
  image_uri    = "${module.ecr.repository_url}:${var.lambda_image_tag}"

  lambda_execution_role_arn = module.iam.lambda_execution_role_arn
  lambda_timeout            = var.lambda_timeout
  lambda_memory             = var.lambda_memory

  cognito_user_pool_id = module.cognito.user_pool_id
  cognito_client_id    = module.cognito.client_id

  dynamodb_products_table       = module.dynamodb.products_table_name
  dynamodb_inventory_table      = module.dynamodb.inventory_table_name
  dynamodb_webhook_events_table = module.dynamodb.webhook_events_table_name
  dynamodb_tenant_config_table  = module.dynamodb.tenant_config_table_name
  dynamodb_feature_flags_table  = module.dynamodb.feature_flags_table_name

  s3_bucket_name = module.s3.bucket_name

  rds_host            = module.rds.address
  rds_database_name   = var.rds_db_name
  rds_master_username = module.rds.master_username
  rds_master_password = module.rds.master_password

  tenants = var.tenants
}
