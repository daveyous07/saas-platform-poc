# AWS Provider Configuration
provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project     = var.project_name
      Environment = var.environment
      ManagedBy   = "Terraform"
    }
  }
}

# Data source: Current AWS account ID
data "aws_caller_identity" "current" {}

# Data source: Current AWS region
data "aws_region" "current" {}

# Random provider for generating unique resource names
provider "random" {}
