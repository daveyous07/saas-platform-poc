# DynamoDB Module Outputs

output "products_table_name" {
  description = "DynamoDB Products table name"
  value       = aws_dynamodb_table.products.name
}

output "products_table_arn" {
  description = "DynamoDB Products table ARN"
  value       = aws_dynamodb_table.products.arn
}

output "inventory_table_name" {
  description = "DynamoDB Inventory table name"
  value       = aws_dynamodb_table.inventory.name
}

output "inventory_table_arn" {
  description = "DynamoDB Inventory table ARN"
  value       = aws_dynamodb_table.inventory.arn
}

output "webhook_events_table_name" {
  description = "DynamoDB Webhook Events table name"
  value       = aws_dynamodb_table.webhook_events.name
}

output "webhook_events_table_arn" {
  description = "DynamoDB Webhook Events table ARN"
  value       = aws_dynamodb_table.webhook_events.arn
}

output "tenant_config_table_name" {
  description = "DynamoDB Tenant Config table name"
  value       = aws_dynamodb_table.tenant_config.name
}

output "tenant_config_table_arn" {
  description = "DynamoDB Tenant Config table ARN"
  value       = aws_dynamodb_table.tenant_config.arn
}

output "feature_flags_table_name" {
  description = "DynamoDB Feature Flags table name"
  value       = aws_dynamodb_table.feature_flags.name
}

output "feature_flags_table_arn" {
  description = "DynamoDB Feature Flags table ARN"
  value       = aws_dynamodb_table.feature_flags.arn
}

output "table_names" {
  description = "List of all DynamoDB table names"
  value = [
    aws_dynamodb_table.products.name,
    aws_dynamodb_table.inventory.name,
    aws_dynamodb_table.webhook_events.name,
    aws_dynamodb_table.tenant_config.name,
    aws_dynamodb_table.feature_flags.name
  ]
}

output "table_arns" {
  description = "List of all DynamoDB table ARNs"
  value = [
    aws_dynamodb_table.products.arn,
    aws_dynamodb_table.inventory.arn,
    aws_dynamodb_table.webhook_events.arn,
    aws_dynamodb_table.tenant_config.arn,
    aws_dynamodb_table.feature_flags.arn
  ]
}
