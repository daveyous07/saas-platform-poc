# ECR Module - Container Registry for the Lambda container image
# CI builds an image, pushes it here, then Lambda is pointed at it.

resource "aws_ecr_repository" "lambda" {
  name                 = "${var.project_name}-api-${var.environment}"
  image_tag_mutability = "IMMUTABLE" # a tag like "abc123" always means the same image, never silently changes

  image_scanning_configuration {
    scan_on_push = true # AWS scans each pushed image for known CVEs
  }

  tags = {
    Name = "${var.project_name}-ecr"
  }
}

# Without this, old images accumulate forever and cost storage money.
# Keep the last 10 - plenty for rollback, cheap to store.
resource "aws_ecr_lifecycle_policy" "lambda" {
  repository = aws_ecr_repository.lambda.name

  policy = jsonencode({
    rules = [
      {
        rulePriority = 1
        description  = "Keep last 10 images"
        selection = {
          tagStatus   = "any"
          countType   = "imageCountMoreThan"
          countNumber = 10
        }
        action = {
          type = "expire"
        }
      }
    ]
  })
}
