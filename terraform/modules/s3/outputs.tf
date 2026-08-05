# S3 Module Outputs

output "bucket_name" {
  description = "S3 bucket name"
  value       = aws_s3_bucket.tenant_storage.id
}

output "bucket_arn" {
  description = "S3 bucket ARN"
  value       = aws_s3_bucket.tenant_storage.arn
}

output "bucket_region" {
  description = "S3 bucket region"
  value       = aws_s3_bucket.tenant_storage.region
}

output "tenant_bucket_paths" {
  description = "S3 paths for each tenant"
  value = {
    for tenant in var.tenants : tenant => "s3://${aws_s3_bucket.tenant_storage.id}/tenants/${tenant}/"
  }
}
