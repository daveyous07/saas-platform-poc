variable "aws_region" {
  description = "AWS region for resource deployment"
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "Environment name"
  type        = string
  default     = "dev"
}

variable "project_name" {
  description = "Project name prefix for all resources"
  type        = string
  default     = "multi-tenant-poc"
}

variable "tenants" {
  description = "List of tenant identifiers"
  type        = list(string)
  default     = ["tenant-alpha", "tenant-beta"]
}

variable "cognito_admin_email" {
  description = "Email for initial Cognito admin user"
  type        = string
  default     = "admin@example.com"
}

variable "lambda_timeout" {
  description = "Lambda function timeout in seconds"
  type        = number
  default     = 30
}

variable "lambda_memory" {
  description = "Lambda function memory in MB"
  type        = number
  default     = 256
}
