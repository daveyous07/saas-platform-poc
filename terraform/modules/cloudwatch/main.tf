# CloudWatch Module - Logging and Monitoring
# Creates log groups and retention policies

# ============================================================================
# Lambda Log Group
# ============================================================================
# Centralized logging for all Lambda functions

resource "aws_cloudwatch_log_group" "lambda" {
  name              = "/aws/lambda/${var.project_name}-${var.environment}"
  retention_in_days = var.log_retention_days

  tags = {
    Name = "${var.project_name}-lambda-logs"
  }
}

# ============================================================================
# API Gateway Log Group
# ============================================================================
# NOTE: Owned by the lambda_api module (it's wired directly into the API
# Gateway stage's access_log_settings there). Not duplicated here to avoid
# a naming collision.

# ============================================================================
# Application Log Group
# ============================================================================
# For application-level logging

resource "aws_cloudwatch_log_group" "application" {
  name              = "/aws/application/${var.project_name}-${var.environment}"
  retention_in_days = var.log_retention_days

  tags = {
    Name = "${var.project_name}-application-logs"
  }
}

# ============================================================================
# Metric Alarms
# ============================================================================
# Alert on errors and performance issues

resource "aws_cloudwatch_metric_alarm" "lambda_errors" {
  alarm_name          = "${var.project_name}-lambda-errors-${var.environment}"
  comparison_operator = "GreaterThanOrEqualToThreshold"
  evaluation_periods  = 1
  metric_name         = "Errors"
  namespace           = "AWS/Lambda"
  period              = 300
  statistic           = "Sum"
  threshold           = 10
  alarm_description   = "Alert when Lambda errors exceed 10 in 5 minutes"
  treat_missing_data  = "notBreaching"

  tags = {
    Name = "${var.project_name}-lambda-errors-alarm"
  }
}

resource "aws_cloudwatch_metric_alarm" "lambda_duration" {
  alarm_name          = "${var.project_name}-lambda-duration-${var.environment}"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 2
  metric_name         = "Duration"
  namespace           = "AWS/Lambda"
  period              = 300
  statistic           = "Average"
  threshold           = 5000  # 5 seconds in milliseconds
  alarm_description   = "Alert when Lambda average duration exceeds 5 seconds"
  treat_missing_data  = "notBreaching"

  tags = {
    Name = "${var.project_name}-lambda-duration-alarm"
  }
}

# ============================================================================
# Log Filters
# ============================================================================
# Extract metrics from logs

resource "aws_cloudwatch_log_metric_filter" "lambda_errors" {
  name           = "${var.project_name}-lambda-errors-filter"
  log_group_name = aws_cloudwatch_log_group.lambda.name
  pattern        = "[ERROR]"

  metric_transformation {
    name      = "ErrorCount"
    namespace = "${var.project_name}/Lambda"
    value     = "1"
  }
}

resource "aws_cloudwatch_log_metric_filter" "lambda_warnings" {
  name           = "${var.project_name}-lambda-warnings-filter"
  log_group_name = aws_cloudwatch_log_group.lambda.name
  pattern        = "[WARNING]"

  metric_transformation {
    name      = "WarningCount"
    namespace = "${var.project_name}/Lambda"
    value     = "1"
  }
}

# ============================================================================
# Dashboard
# ============================================================================
# Overview of key metrics

resource "aws_cloudwatch_dashboard" "main" {
  dashboard_name = "${var.project_name}-${var.environment}"

  dashboard_body = jsonencode({
    widgets = [
      {
        type = "metric"
        properties = {
          metrics = [
            ["AWS/Lambda", "Invocations", { stat = "Sum" }],
            [".", "Errors", { stat = "Sum" }],
            [".", "Duration", { stat = "Average" }],
            [".", "ConcurrentExecutions", { stat = "Maximum" }]
          ]
          period = 300
          stat   = "Average"
          region = data.aws_region.current.name
          title  = "Lambda Metrics"
        }
      },
      {
        type = "log"
        properties = {
          query   = "fields @timestamp, @message, @duration | stats count() as RequestCount by @message"
          region  = data.aws_region.current.name
          title   = "Error Distribution"
        }
      }
    ]
  })
}

# ============================================================================
# Data Sources
# ============================================================================

data "aws_region" "current" {
  provider = aws
}
