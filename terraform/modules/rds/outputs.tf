# RDS Module Outputs

output "endpoint" {
  description = "RDS database endpoint (host:port)"
  value       = aws_db_instance.main.endpoint
  sensitive   = true
}

output "address" {
  description = "RDS database hostname (no port)"
  value       = aws_db_instance.main.address
  sensitive   = true
}

output "master_password" {
  description = "RDS master password (also stored in Secrets Manager)"
  value       = random_password.db_password.result
  sensitive   = true
}

output "instance_id" {
  description = "RDS instance identifier"
  value       = aws_db_instance.main.identifier
}

output "engine_version" {
  description = "PostgreSQL engine version"
  value       = aws_db_instance.main.engine_version
}

output "database_name" {
  description = "Database name"
  value       = aws_db_instance.main.db_name
}

output "master_username" {
  description = "Master username"
  value       = aws_db_instance.main.username
  sensitive   = true
}

output "master_password_secret_arn" {
  description = "ARN of Secrets Manager secret containing database password"
  value       = aws_secretsmanager_secret.db_password.arn
}

output "security_group_id" {
  description = "RDS security group ID"
  value       = aws_security_group.rds.id
}

output "vpc_id" {
  description = "VPC ID"
  value       = aws_vpc.main.id
}
