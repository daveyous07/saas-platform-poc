variable "project_name" {
  type = string
}

variable "environment" {
  type = string
}

variable "aws_region" {
  type = string
}

variable "image_uri" {
  description = "Full ECR image URI (repository_url:tag) to deploy"
  type        = string
}

variable "lambda_execution_role_arn" {
  type = string
}

variable "lambda_timeout" {
  type    = number
  default = 30
}

variable "lambda_memory" {
  type    = number
  default = 512
}

variable "cognito_user_pool_id" {
  type = string
}

variable "cognito_client_id" {
  type      = string
  sensitive = true
}

variable "dynamodb_products_table" {
  type = string
}

variable "dynamodb_inventory_table" {
  type = string
}

variable "dynamodb_webhook_events_table" {
  type = string
}

variable "dynamodb_tenant_config_table" {
  type = string
}

variable "dynamodb_feature_flags_table" {
  type = string
}

variable "s3_bucket_name" {
  type = string
}

variable "rds_host" {
  type = string
}

variable "rds_database_name" {
  type = string
}

variable "rds_master_username" {
  type      = string
  sensitive = true
}

variable "rds_master_password" {
  type      = string
  sensitive = true
}

variable "tenants" {
  type = list(string)
}

variable "extra_environment_variables" {
  description = "Additional environment variables to merge in"
  type        = map(string)
  default     = {}
}
