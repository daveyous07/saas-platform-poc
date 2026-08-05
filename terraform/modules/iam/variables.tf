# IAM Module Variables

variable "project_name" {
  description = "Project name"
  type        = string
}

variable "environment" {
  description = "Environment name"
  type        = string
}

variable "aws_account_id" {
  description = "AWS Account ID"
  type        = string
}

variable "aws_region" {
  description = "AWS Region"
  type        = string
}

variable "dynamodb_table_names" {
  description = "List of DynamoDB table names for Lambda access"
  type        = list(string)
}

variable "s3_bucket_name" {
  description = "S3 bucket name for Lambda access"
  type        = string
}

variable "rds_instance_id" {
  description = "RDS instance identifier for Lambda access"
  type        = string
}

variable "github_repository" {
  description = "GitHub repository (owner/repo) for OIDC trust"
  type        = string
  default     = ""
}

variable "github_branch" {
  description = "GitHub branch allowed to deploy"
  type        = string
  default     = "main"
}
