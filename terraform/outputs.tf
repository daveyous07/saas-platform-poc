# Root Module Outputs - Export important resource identifiers

# ============================================================================
# Cognito Outputs
# ============================================================================

output "cognito_user_pool_id" {
  description = "Cognito User Pool ID"
  value       = module.cognito.user_pool_id
}

output "cognito_user_pool_arn" {
  description = "Cognito User Pool ARN"
  value       = module.cognito.user_pool_arn
}

output "cognito_client_id" {
  description = "Cognito App Client ID (for frontend)"
  value       = module.cognito.client_id
  sensitive   = true
}

output "cognito_region" {
  description = "AWS region where Cognito is deployed"
  value       = var.aws_region
}

output "cognito_jwks_url" {
  description = "URL to Cognito JWKS for JWT validation"
  value       = "https://cognito-idp.${var.aws_region}.amazonaws.com/${module.cognito.user_pool_id}/.well-known/jwks.json"
}

output "cognito_issuer_url" {
  description = "Cognito token issuer URL"
  value       = "https://cognito-idp.${var.aws_region}.amazonaws.com/${module.cognito.user_pool_id}"
}

# ============================================================================
# DynamoDB Outputs
# ============================================================================

output "dynamodb_products_table" {
  description = "DynamoDB Products table name"
  value       = module.dynamodb.products_table_name
}

output "dynamodb_inventory_table" {
  description = "DynamoDB Inventory table name"
  value       = module.dynamodb.inventory_table_name
}

output "dynamodb_webhook_events_table" {
  description = "DynamoDB Webhook Events table name"
  value       = module.dynamodb.webhook_events_table_name
}

output "dynamodb_tenant_config_table" {
  description = "DynamoDB Tenant Config table name"
  value       = module.dynamodb.tenant_config_table_name
}

output "dynamodb_feature_flags_table" {
  description = "DynamoDB Feature Flags table name"
  value       = module.dynamodb.feature_flags_table_name
}

# ============================================================================
# S3 Outputs
# ============================================================================

output "s3_bucket_name" {
  description = "S3 bucket name for tenant files and images"
  value       = module.s3.bucket_name
}

output "s3_bucket_arn" {
  description = "S3 bucket ARN"
  value       = module.s3.bucket_arn
}

output "s3_tenant_folders" {
  description = "S3 folder paths for each tenant"
  value = {
    for tenant in var.tenants : tenant => "s3://${module.s3.bucket_name}/tenants/${tenant}/"
  }
}

# ============================================================================
# RDS Outputs
# ============================================================================

output "rds_endpoint" {
  description = "RDS database endpoint (hostname:port)"
  value       = module.rds.endpoint
  sensitive   = true
}

output "rds_instance_id" {
  description = "RDS instance identifier"
  value       = module.rds.instance_id
}

output "rds_database_name" {
  description = "RDS database name"
  value       = var.rds_db_name
}

output "rds_master_username" {
  description = "RDS master username"
  value       = var.rds_master_username
  sensitive   = true
}

output "rds_engine_version" {
  description = "RDS PostgreSQL engine version"
  value       = module.rds.engine_version
}

# ============================================================================
# IAM Outputs
# ============================================================================

output "lambda_execution_role_arn" {
  description = "ARN of Lambda execution role"
  value       = module.iam.lambda_execution_role_arn
}

output "github_oidc_role_arn" {
  description = "ARN of GitHub Actions deployment role (for CI/CD)"
  value       = module.iam.github_oidc_role_arn
}

# ============================================================================
# Lambda API Outputs
# ============================================================================

output "api_url" {
  description = "Live HTTPS URL for the deployed API"
  value       = module.lambda_api.api_url
}

# ============================================================================
# CloudWatch Outputs
# ============================================================================

output "cloudwatch_log_group_name" {
  description = "CloudWatch Log Group for Lambda functions"
  value       = module.cloudwatch.log_group_name
}

# ============================================================================
# AWS Account Information
# ============================================================================

output "aws_account_id" {
  description = "AWS Account ID"
  value       = data.aws_caller_identity.current.account_id
}

output "aws_region" {
  description = "AWS Region"
  value       = var.aws_region
}

# ============================================================================
# Environment Summary
# ============================================================================

output "environment_summary" {
  description = "Summary of deployed environment"
  value = {
    project     = var.project_name
    environment = var.environment
    region      = var.aws_region
    account_id  = data.aws_caller_identity.current.account_id
    tenants     = var.tenants
    created_at  = timestamp()
  }
}

# ============================================================================
# Next Steps for Developer
# ============================================================================

output "deployment_guide" {
  description = "Next steps after infrastructure is created"
  value       = <<-EOT
    ✅ Infrastructure created successfully!

    Next steps:
    1. Create Cognito users:
       aws cognito-idp admin-create-user \
         --user-pool-id ${module.cognito.user_pool_id} \
         --username admin@coffee.com \
         --user-attributes Name=email,Value=admin@coffee.com Name=custom:tenant_id,Value=coffee-corner

    2. Deploy Lambda functions (Phase 4)

    3. Create API Gateway endpoints (Phase 5)

    4. Configure GitHub Actions OIDC:
       Role ARN: ${module.iam.github_oidc_role_arn}

    5. Test with sample requests to validate tenant isolation

    Useful commands:
    - View DynamoDB tables: aws dynamodb list-tables
    - View S3 bucket: aws s3 ls ${module.s3.bucket_name}
    - View RDS instance: aws rds describe-db-instances --db-instance-identifier ${module.rds.instance_id}
    - Cleanup: terraform destroy
  EOT
}
