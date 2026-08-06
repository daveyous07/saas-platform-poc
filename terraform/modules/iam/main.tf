# IAM Module - Identity and Access Management
# Creates AWS IAM roles and policies for Lambda and GitHub Actions

# ============================================================================
# Lambda Execution Role
# ============================================================================
# This role is assumed by Lambda functions
# It grants permission to access DynamoDB, S3, RDS, CloudWatch, Secrets

resource "aws_iam_role" "lambda_execution" {
  name = "${var.project_name}-lambda-execution-role-${var.environment}"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
        Action = "sts:AssumeRole"
      }
    ]
  })

  tags = {
    Name = "${var.project_name}-lambda-execution-role"
  }
}

# ============================================================================
# Lambda CloudWatch Logs Policy
# ============================================================================
# Allow Lambda to write logs to CloudWatch

resource "aws_iam_role_policy" "lambda_logs" {
  name = "${var.project_name}-lambda-logs-policy"
  role = aws_iam_role.lambda_execution.id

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
        Resource = "arn:aws:logs:${var.aws_region}:${var.aws_account_id}:log-group:/aws/lambda/*"
      }
    ]
  })
}

# ============================================================================
# Lambda DynamoDB Policy
# ============================================================================
# Allow Lambda to read/write DynamoDB tables

resource "aws_iam_role_policy" "lambda_dynamodb" {
  name = "${var.project_name}-lambda-dynamodb-policy"
  role = aws_iam_role.lambda_execution.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "dynamodb:GetItem",
          "dynamodb:Query",
          "dynamodb:Scan",
          "dynamodb:PutItem",
          "dynamodb:UpdateItem",
          "dynamodb:DeleteItem",
          "dynamodb:BatchGetItem",
          "dynamodb:BatchWriteItem"
        ]
        Resource = [
          for table_name in var.dynamodb_table_names : "arn:aws:dynamodb:${var.aws_region}:${var.aws_account_id}:table/${table_name}"
        ]
      }
    ]
  })
}

# ============================================================================
# Lambda S3 Policy
# ============================================================================
# Allow Lambda to read/write S3 objects

resource "aws_iam_role_policy" "lambda_s3" {
  name = "${var.project_name}-lambda-s3-policy"
  role = aws_iam_role.lambda_execution.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject",
          "s3:DeleteObject",
          "s3:ListBucket"
        ]
        Resource = [
          "arn:aws:s3:::${var.s3_bucket_name}",
          "arn:aws:s3:::${var.s3_bucket_name}/*"
        ]
      }
    ]
  })
}

# ============================================================================
# Lambda RDS Policy
# ============================================================================
# Allow Lambda to connect to RDS using IAM authentication

resource "aws_iam_role_policy" "lambda_rds" {
  name = "${var.project_name}-lambda-rds-policy"
  role = aws_iam_role.lambda_execution.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "rds-db:connect"
        ]
        Resource = "arn:aws:rds-db:${var.aws_region}:${var.aws_account_id}:dbuser:${var.rds_instance_id}/*"
      }
    ]
  })
}

# ============================================================================
# Lambda Secrets Manager Policy
# ============================================================================
# Allow Lambda to retrieve secrets

resource "aws_iam_role_policy" "lambda_secrets" {
  name = "${var.project_name}-lambda-secrets-policy"
  role = aws_iam_role.lambda_execution.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "secretsmanager:GetSecretValue",
          "secretsmanager:DescribeSecret"
        ]
        Resource = "arn:aws:secretsmanager:${var.aws_region}:${var.aws_account_id}:secret:${var.project_name}/*"
      }
    ]
  })
}

# ============================================================================
# GitHub Actions OIDC Provider
# ============================================================================
# Creates trust relationship between GitHub Actions and AWS IAM

resource "aws_iam_openid_connect_provider" "github" {
  # Only create if github_repository is provided
  count = var.github_repository != "" ? 1 : 0

  url            = "https://token.actions.githubusercontent.com"
  client_id_list = ["sts.amazonaws.com"]
  # Fetched live from GitHub's actual TLS cert (below) instead of a
  # hardcoded value - GitHub has rotated this thumbprint before, and a
  # stale one causes AssumeRoleWithWebIdentity to fail with a generic
  # "Not authorized" error that gives no hint the thumbprint is the cause.
  thumbprint_list = [data.tls_certificate.github.certificates[0].sha1_fingerprint]

  tags = {
    Name = "${var.project_name}-github-oidc-provider"
  }
}

# ============================================================================
# GitHub Actions Deployment Role
# ============================================================================
# Assumed by GitHub Actions workflows for deployment

resource "aws_iam_role" "github_oidc" {
  # Only create if github_repository is provided
  count = var.github_repository != "" ? 1 : 0

  name = "${var.project_name}-github-oidc-role-${var.environment}"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = {
          Federated = "arn:aws:iam::${var.aws_account_id}:oidc-provider/token.actions.githubusercontent.com"
        }
        Action = "sts:AssumeRoleWithWebIdentity"
        Condition = {
          StringEquals = {
            "token.actions.githubusercontent.com:aud" = "sts.amazonaws.com"
          }
          StringLike = {
            # GitHub's actual sub claim includes "immutable IDs" appended
            # with @, e.g. "repo:owner@123/repo@456:ref:refs/heads/master" -
            # not the plain "repo:owner/repo:ref:..." you'd expect from the
            # docs examples. Wildcards absorb the @<id> suffixes; owner and
            # repo name prefixes are still exact-matched.
            # A job that specifies `environment: production` gets an OIDC
            # token whose sub claim is scoped to that environment instead
            # of the branch ref - repo:owner/repo:environment:production,
            # NOT repo:owner/repo:ref:refs/heads/master. Our Deploy job
            # started doing this the moment we added the approval gate.
            # Accept both shapes so this doesn't silently break again if
            # environment usage changes.
            "token.actions.githubusercontent.com:sub" = [
              "repo:${split("/", var.github_repository)[0]}*/${split("/", var.github_repository)[1]}*:ref:refs/heads/${var.github_branch}",
              "repo:${split("/", var.github_repository)[0]}*/${split("/", var.github_repository)[1]}*:environment:production"
            ]
          }
        }
      }
    ]
  })

  tags = {
    Name = "${var.project_name}-github-oidc-role"
  }
}

# ============================================================================
# GitHub Actions Terraform Deploy Policy
# ============================================================================
# Allows GitHub Actions to run terraform apply

resource "aws_iam_role_policy" "github_terraform_deploy" {
  count = var.github_repository != "" ? 1 : 0

  name = "${var.project_name}-github-terraform-deploy-policy"
  role = aws_iam_role.github_oidc[0].id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          # API Gateway
          "apigateway:*",
          # Lambda
          "lambda:*",
          # Cognito
          "cognito-idp:*",
          # DynamoDB
          "dynamodb:*",
          # RDS
          "rds:*",
          # S3
          "s3:*",
          # IAM
          "iam:*",
          # CloudWatch
          "cloudwatch:*",
          "logs:*",
          # Secrets Manager
          "secretsmanager:*",
          # EC2 - the RDS module creates its own VPC/subnets/security group
          "ec2:*",
          # KMS - RDS encryption key
          "kms:*",
          # ECR - push/pull the Lambda container image
          "ecr:*"
        ]
        Resource = "*"
      }
    ]
  })
}

# ============================================================================
# Data Source: GitHub OIDC Provider Thumbprint
# ============================================================================
# The thumbprint is used to verify GitHub's certificate chain
# Currently hardcoded, but could be retrieved dynamically

data "tls_certificate" "github" {
  url = "https://token.actions.githubusercontent.com"
}
