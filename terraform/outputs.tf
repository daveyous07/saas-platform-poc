output "cognito_user_pool_id" {
  description = "Cognito User Pool ID"
  value       = aws_cognito_user_pool.main.id
}

output "cognito_user_pool_arn" {
  description = "Cognito User Pool ARN"
  value       = aws_cognito_user_pool.main.arn
}

output "cognito_client_id" {
  description = "Cognito App Client ID"
  value       = aws_cognito_user_pool_client.main.id
}

output "cognito_identity_provider_url" {
  description = "Cognito Identity Provider URL"
  value       = "https://cognito-idp.${var.aws_region}.amazonaws.com/${aws_cognito_user_pool.main.id}"
}

output "s3_bucket_name" {
  description = "S3 bucket name for tenant data storage"
  value       = aws_s3_bucket.tenant_storage.id
}

output "s3_bucket_arn" {
  description = "S3 bucket ARN"
  value       = aws_s3_bucket.tenant_storage.arn
}

output "lambda_function_name" {
  description = "Lambda function name"
  value       = aws_lambda_function.tenant_router.function_name
}

output "lambda_function_arn" {
  description = "Lambda function ARN"
  value       = aws_lambda_function.tenant_router.arn
}

output "lambda_execution_role_arn" {
  description = "Lambda execution role ARN"
  value       = aws_iam_role.lambda_execution_role.arn
}

output "created_tenants" {
  description = "List of created tenant identifiers"
  value       = var.tenants
}

output "s3_tenant_folders" {
  description = "S3 folder paths for each tenant"
  value = {
    for tenant in var.tenants : tenant => "s3://${aws_s3_bucket.tenant_storage.id}/${tenant}/"
  }
}
