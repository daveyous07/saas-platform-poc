# IAM Module Outputs

output "lambda_execution_role_arn" {
  description = "ARN of Lambda execution role"
  value       = aws_iam_role.lambda_execution.arn
}

output "lambda_execution_role_name" {
  description = "Name of Lambda execution role"
  value       = aws_iam_role.lambda_execution.name
}

output "github_oidc_role_arn" {
  description = "ARN of GitHub Actions OIDC role"
  value       = try(aws_iam_role.github_oidc[0].arn, "")
}

output "github_oidc_provider_arn" {
  description = "ARN of GitHub OIDC provider"
  value       = try(aws_iam_openid_connect_provider.github[0].arn, "")
}
