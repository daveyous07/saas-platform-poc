# DynamoDB Module Variables

variable "project_name" {
  description = "Project name"
  type        = string
}

variable "environment" {
  description = "Environment name"
  type        = string
}

variable "tenants" {
  description = "List of tenant identifiers"
  type        = list(string)
}
