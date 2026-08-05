# Root Module Variables

variable "aws_region" {
  description = "AWS region for resource deployment"
  type        = string
  default     = "us-east-1"

  validation {
    condition     = can(regex("^[a-z]{2}-[a-z]+-\\d{1}$", var.aws_region))
    error_message = "AWS region must be a valid region format (e.g., us-east-1)."
  }
}

variable "environment" {
  description = "Environment name (dev, staging, production)"
  type        = string
  default     = "dev"

  validation {
    condition     = contains(["dev", "staging", "production"], var.environment)
    error_message = "Environment must be dev, staging, or production."
  }
}

variable "project_name" {
  description = "Project name for resource naming"
  type        = string
  default     = "saas-platform"

  validation {
    condition     = can(regex("^[a-z0-9-]{3,30}$", var.project_name))
    error_message = "Project name must be 3-30 lowercase alphanumeric characters with hyphens."
  }
}

# Tenant Configuration
variable "tenants" {
  description = "List of tenant identifiers (store names)"
  type        = list(string)
  default     = ["coffee-corner", "tech-haven", "pet-paradise"]

  validation {
    condition     = length(var.tenants) > 0 && length(var.tenants) <= 10
    error_message = "Must have 1-10 tenants."
  }
}

# Cognito Configuration
variable "cognito_admin_email" {
  description = "Email for Cognito admin user"
  type        = string
  default     = "admin@example.com"

  validation {
    condition     = can(regex("^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$", var.cognito_admin_email))
    error_message = "Must be a valid email address."
  }
}

# OIDC Configuration
variable "google_oauth_client_id" {
  description = "Google OAuth2 Client ID (from Google Cloud Console)"
  type        = string
  sensitive   = true
  default     = ""
}

variable "google_oauth_client_secret" {
  description = "Google OAuth2 Client Secret (from Google Cloud Console)"
  type        = string
  sensitive   = true
  default     = ""
}

variable "github_oauth_client_id" {
  description = "GitHub OAuth App Client ID"
  type        = string
  sensitive   = true
  default     = ""
}

variable "github_oauth_client_secret" {
  description = "GitHub OAuth App Client Secret"
  type        = string
  sensitive   = true
  default     = ""
}

variable "microsoft_oauth_client_id" {
  description = "Microsoft (Entra ID) OAuth Client ID"
  type        = string
  sensitive   = true
  default     = ""
}

variable "microsoft_oauth_client_secret" {
  description = "Microsoft OAuth Client Secret"
  type        = string
  sensitive   = true
  default     = ""
}

# Lambda Configuration
variable "lambda_timeout" {
  description = "Lambda function timeout in seconds"
  type        = number
  default     = 30

  validation {
    condition     = var.lambda_timeout >= 1 && var.lambda_timeout <= 900
    error_message = "Lambda timeout must be between 1 and 900 seconds."
  }
}

variable "lambda_memory" {
  description = "Lambda function memory in MB"
  type        = number
  default     = 256

  validation {
    condition     = contains([128, 256, 512, 1024, 2048], var.lambda_memory)
    error_message = "Lambda memory must be 128, 256, 512, 1024, or 2048 MB."
  }
}

variable "lambda_image_tag" {
  description = "Container image tag to deploy (CI overrides this with the git commit SHA)"
  type        = string
  default     = "latest"
}

# GitHub Actions OIDC Configuration
variable "github_repository" {
  description = "GitHub repository (owner/repo) for OIDC trust"
  type        = string
  default     = ""
}

variable "github_branch" {
  description = "GitHub branch to allow deployments from (default: main)"
  type        = string
  default     = "main"
}

# RDS Configuration
variable "rds_instance_class" {
  description = "RDS instance class (must be free tier eligible)"
  type        = string
  default     = "db.t3.micro"

  validation {
    condition     = contains(["db.t3.micro", "db.t4g.micro"], var.rds_instance_class)
    error_message = "RDS instance class must be free tier eligible (db.t3.micro or db.t4g.micro)."
  }
}

variable "rds_allocated_storage" {
  description = "Allocated storage for RDS in GB (free tier: 20GB)"
  type        = number
  default     = 20

  validation {
    condition     = var.rds_allocated_storage >= 20 && var.rds_allocated_storage <= 20
    error_message = "RDS allocated storage must be 20GB (free tier limit)."
  }
}

variable "rds_db_name" {
  description = "RDS database name"
  type        = string
  default     = "saasdb"

  validation {
    condition     = can(regex("^[a-z][a-z0-9]*$", var.rds_db_name))
    error_message = "Database name must start with lowercase letter and contain only lowercase letters and numbers."
  }
}

variable "rds_master_username" {
  description = "RDS master username"
  type        = string
  default     = "postgres"
}

# Cost Optimization Tags
variable "cost_center" {
  description = "Cost center for billing tracking"
  type        = string
  default     = "engineering"
}

variable "owner_email" {
  description = "Owner email for notifications"
  type        = string
  default     = "engineering@example.com"
}
