terraform {
  required_version = ">= 1.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

# ============================================================================
# COGNITO USER POOL (Authentication & Identity)
# ============================================================================

resource "aws_cognito_user_pool" "main" {
  name                     = "${var.project_name}-user-pool"
  auto_verified_attributes = ["email"]
  mfa_configuration        = "OFF"

  # Custom attributes for tenant isolation
  schema {
    attribute_data_type      = "String"
    mutable                  = false
    name                     = "email"
    required                 = true
    developer_only_attribute = false
  }

  schema {
    attribute_data_type      = "String"
    mutable                  = false
    name                     = "tenant_id"
    required                 = true
    developer_only_attribute = false
  }

  # Password policy
  password_policy {
    minimum_length                   = 8
    require_lowercase                = true
    require_numbers                  = true
    require_symbols                  = true
    require_uppercase                = true
    temporary_password_validity_days = 3
  }

  # Token validity
  token_validity_units {
    access_token  = "hours"
    id_token      = "hours"
    refresh_token = "days"
  }

  access_token_validity  = 1
  id_token_validity      = 1
  refresh_token_validity = 30

  tags = {
    Environment = var.environment
    Project     = var.project_name
  }
}

# Cognito User Pool Client
resource "aws_cognito_user_pool_client" "main" {
  name                = "${var.project_name}-app-client"
  user_pool_id        = aws_cognito_user_pool.main.id
  explicit_auth_flows = ["ADMIN_NO_SRP_AUTH", "ALLOW_REFRESH_TOKEN_AUTH"]
  prevent_user_existence_errors = "LEGACY"

  read_attributes  = ["email", "custom:tenant_id"]
  write_attributes = ["email"]
}

# ============================================================================
# S3 BUCKET (Tenant-Isolated Data Storage)
# ============================================================================

resource "aws_s3_bucket" "tenant_storage" {
  bucket = "${var.project_name}-storage-${data.aws_caller_identity.current.account_id}-${var.aws_region}"

  tags = {
    Environment = var.environment
    Project     = var.project_name
  }
}

# Block public access
resource "aws_s3_bucket_public_access_block" "tenant_storage" {
  bucket = aws_s3_bucket.tenant_storage.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# Enable versioning
resource "aws_s3_bucket_versioning" "tenant_storage" {
  bucket = aws_s3_bucket.tenant_storage.id

  versioning_configuration {
    status = "Enabled"
  }
}

# Server-side encryption (SSE-S3, free)
resource "aws_s3_bucket_server_side_encryption_configuration" "tenant_storage" {
  bucket = aws_s3_bucket.tenant_storage.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# Create tenant folder structure (using empty objects)
resource "aws_s3_object" "tenant_folder" {
  for_each = toset(var.tenants)

  bucket = aws_s3_bucket.tenant_storage.id
  key    = "${each.value}/.placeholder"
  source = "/dev/null"

  depends_on = [aws_s3_bucket.tenant_storage]
}

# ============================================================================
# IAM ROLES & POLICIES (Lambda Execution)
# ============================================================================

resource "aws_iam_role" "lambda_execution_role" {
  name = "${var.project_name}-lambda-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })

  tags = {
    Environment = var.environment
    Project     = var.project_name
  }
}

# Allow Lambda to write logs to CloudWatch
resource "aws_iam_role_policy" "lambda_logs" {
  name = "${var.project_name}-lambda-logs"
  role = aws_iam_role.lambda_execution_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "arn:aws:logs:${var.aws_region}:${data.aws_caller_identity.current.account_id}:*"
      }
    ]
  })
}

# Allow Lambda to access S3 with tenant prefix restriction
resource "aws_iam_role_policy" "lambda_s3_access" {
  name = "${var.project_name}-lambda-s3-access"
  role = aws_iam_role.lambda_execution_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject",
          "s3:ListBucket"
        ]
        Resource = [
          aws_s3_bucket.tenant_storage.arn,
          "${aws_s3_bucket.tenant_storage.arn}/*"
        ]
      }
    ]
  })
}

# ============================================================================
# LAMBDA FUNCTION (Tenant Router)
# ============================================================================

resource "aws_lambda_function" "tenant_router" {
  filename            = "lambda_function.zip"
  function_name       = "${var.project_name}-tenant-router"
  role                = aws_iam_role.lambda_execution_role.arn
  handler             = "index.handler"
  runtime             = "nodejs18.x"
  timeout             = var.lambda_timeout
  memory_size         = var.lambda_memory
  source_code_hash    = filebase64sha256("lambda_function.zip")

  environment {
    variables = {
      S3_BUCKET_NAME = aws_s3_bucket.tenant_storage.id
      COGNITO_REGION = var.aws_region
      ALLOWED_TENANTS = join(",", var.tenants)
    }
  }

  depends_on = [aws_iam_role_policy.lambda_logs, aws_iam_role_policy.lambda_s3_access]

  tags = {
    Environment = var.environment
    Project     = var.project_name
  }
}

# CloudWatch Log Group (explicit)
resource "aws_cloudwatch_log_group" "lambda_logs" {
  name              = "/aws/lambda/${aws_lambda_function.tenant_router.function_name}"
  retention_in_days = 7

  tags = {
    Environment = var.environment
    Project     = var.project_name
  }
}

# ============================================================================
# DATA SOURCES
# ============================================================================

data "aws_caller_identity" "current" {}

data "aws_region" "current" {
  provider = aws
}
