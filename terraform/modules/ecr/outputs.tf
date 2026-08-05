output "repository_url" {
  description = "ECR repository URL - push images here"
  value       = aws_ecr_repository.lambda.repository_url
}

output "repository_name" {
  value = aws_ecr_repository.lambda.name
}

output "repository_arn" {
  value = aws_ecr_repository.lambda.arn
}
