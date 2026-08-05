# S3 Module - Object Storage for images, documents, and tenant files
# Creates private bucket with tenant folder isolation

resource "random_string" "bucket_suffix" {
  length  = 8
  special = false
  upper   = false
  numeric = true
  lower   = true
}

# ============================================================================
# S3 Bucket
# ============================================================================
# Private bucket for tenant files (images, documents)

resource "aws_s3_bucket" "tenant_storage" {
  bucket = "${var.project_name}-storage-${var.aws_account_id}-${var.aws_region}-${random_string.bucket_suffix.result}"

  tags = {
    Name = "${var.project_name}-tenant-storage"
  }

  lifecycle {
    prevent_destroy = false # Allow destroy during development
  }
}

# ============================================================================
# Block Public Access
# ============================================================================
# Ensure bucket is completely private

resource "aws_s3_bucket_public_access_block" "tenant_storage" {
  bucket = aws_s3_bucket.tenant_storage.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# ============================================================================
# Bucket Versioning
# ============================================================================
# Enable versioning for accidental deletion recovery

resource "aws_s3_bucket_versioning" "tenant_storage" {
  bucket = aws_s3_bucket.tenant_storage.id

  versioning_configuration {
    status = "Enabled"
  }
}

# ============================================================================
# Server-Side Encryption (SSE-S3)
# ============================================================================
# Free encryption at rest (no Secrets Manager overhead)

resource "aws_s3_bucket_server_side_encryption_configuration" "tenant_storage" {
  bucket = aws_s3_bucket.tenant_storage.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256" # Free option
    }
  }
}

# ============================================================================
# Bucket Policy
# ============================================================================
# Allows Lambda to read/write objects

resource "aws_s3_bucket_policy" "tenant_storage" {
  bucket = aws_s3_bucket.tenant_storage.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect    = "Deny"
        Principal = "*"
        Action    = "s3:*"
        Resource = [
          aws_s3_bucket.tenant_storage.arn,
          "${aws_s3_bucket.tenant_storage.arn}/*"
        ]
        Condition = {
          Bool = {
            "aws:SecureTransport" = "false"
          }
        }
      }
    ]
  })
}

# ============================================================================
# Tenant Folder Structure
# ============================================================================
# Create placeholder objects for each tenant's folder

resource "aws_s3_object" "tenant_folders" {
  for_each = toset(var.tenants)

  bucket  = aws_s3_bucket.tenant_storage.id
  key     = "tenants/${each.value}/.placeholder"
  content = ""

  depends_on = [
    aws_s3_bucket_public_access_block.tenant_storage,
    aws_s3_bucket_policy.tenant_storage
  ]
}

# ============================================================================
# Lifecycle Rule
# ============================================================================
# Clean up temporary files (optional)

resource "aws_s3_bucket_lifecycle_configuration" "tenant_storage" {
  bucket = aws_s3_bucket.tenant_storage.id

  rule {
    id     = "delete-temp-files"
    status = "Enabled"

    filter {
      prefix = "temp/"
    }

    expiration {
      days = 7 # Delete temp files after 7 days
    }
  }

  rule {
    id     = "abort-incomplete-uploads"
    status = "Enabled"

    filter {}

    abort_incomplete_multipart_upload {
      days_after_initiation = 7
    }
  }
}

# ============================================================================
# Data Sources
# ============================================================================

data "aws_caller_identity" "current" {}
