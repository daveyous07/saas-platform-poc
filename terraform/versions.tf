terraform {
  # Requires Terraform 1.5+
  required_version = ">= 1.5"

  # Remote state - shared between local dev and GitHub Actions. Without
  # this, CI would have no memory of resources already created locally and
  # would try to create duplicates of everything (a second Cognito pool, a
  # second RDS instance, etc).
  backend "s3" {
    bucket       = "saas-platform-tfstate-868137104211"
    key          = "saas-platform/terraform.tfstate"
    region       = "us-east-1"
    encrypt      = true
    use_lockfile = true # native S3 locking (Terraform 1.10+), no DynamoDB needed
  }

  # Required providers with pinned versions
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }

    random = {
      source  = "hashicorp/random"
      version = "~> 3.5"
    }

    null = {
      source  = "hashicorp/null"
      version = "~> 3.2"
    }
  }
}
