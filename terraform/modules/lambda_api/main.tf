# Lambda + API Gateway Module
# Deploys the FastAPI application (via Mangum) behind an HTTP API Gateway

# ============================================================================
# Lambda Function
# ============================================================================

resource "aws_lambda_function" "api" {
  function_name = "${var.project_name}-api-${var.environment}"
  role          = var.lambda_execution_role_arn
  timeout       = var.lambda_timeout
  memory_size   = var.lambda_memory

  # Container image deployment, not zip. handler/runtime aren't set here -
  # they're baked into the image itself (see Dockerfile.lambda's CMD).
  package_type = "Image"
  image_uri    = var.image_uri

  environment {
    variables = merge(
      {
        ENVIRONMENT                   = var.environment
        AWS_REGION_CONFIG             = var.aws_region
        COGNITO_REGION                = var.aws_region
        COGNITO_USER_POOL_ID          = var.cognito_user_pool_id
        COGNITO_CLIENT_ID             = var.cognito_client_id
        DYNAMODB_PRODUCTS_TABLE       = var.dynamodb_products_table
        DYNAMODB_INVENTORY_TABLE      = var.dynamodb_inventory_table
        DYNAMODB_WEBHOOK_EVENTS_TABLE = var.dynamodb_webhook_events_table
        DYNAMODB_TENANT_CONFIG_TABLE  = var.dynamodb_tenant_config_table
        DYNAMODB_FEATURE_FLAGS_TABLE  = var.dynamodb_feature_flags_table
        S3_BUCKET                     = var.s3_bucket_name
        RDS_HOST                      = var.rds_host
        RDS_PORT                      = "5432"
        RDS_DATABASE                  = var.rds_database_name
        RDS_USER                      = var.rds_master_username
        RDS_PASSWORD                  = var.rds_master_password
        ALLOWED_TENANTS               = join(",", var.tenants)
      },
      var.extra_environment_variables
    )
  }

  tags = {
    Name = "${var.project_name}-api"
  }
}

# ============================================================================
# CloudWatch Log Group (explicit, so we control retention)
# ============================================================================

resource "aws_cloudwatch_log_group" "api" {
  name              = "/aws/lambda/${aws_lambda_function.api.function_name}"
  retention_in_days = 7
}

# ============================================================================
# HTTP API Gateway (cheaper than REST API Gateway)
# ============================================================================

resource "aws_apigatewayv2_api" "main" {
  name          = "${var.project_name}-api-${var.environment}"
  protocol_type = "HTTP"

  cors_configuration {
    allow_origins = ["*"] # Tighten to real frontend domain in production
    allow_methods = ["GET", "POST", "PUT", "DELETE", "OPTIONS"]
    allow_headers = ["Authorization", "Content-Type"]
  }
}

resource "aws_apigatewayv2_integration" "lambda" {
  api_id                 = aws_apigatewayv2_api.main.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.api.invoke_arn
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_route" "default" {
  api_id    = aws_apigatewayv2_api.main.id
  route_key = "$default"
  target    = "integrations/${aws_apigatewayv2_integration.lambda.id}"
}

resource "aws_apigatewayv2_stage" "default" {
  api_id      = aws_apigatewayv2_api.main.id
  name        = "$default"
  auto_deploy = true

  access_log_settings {
    destination_arn = aws_cloudwatch_log_group.api_gateway.arn
    format = jsonencode({
      requestId        = "$context.requestId"
      ip               = "$context.identity.sourceIp"
      requestTime      = "$context.requestTime"
      httpMethod       = "$context.httpMethod"
      routeKey         = "$context.routeKey"
      status           = "$context.status"
      integrationError = "$context.integrationErrorMessage"
    })
  }
}

resource "aws_cloudwatch_log_group" "api_gateway" {
  name              = "/aws/apigateway/${var.project_name}-${var.environment}"
  retention_in_days = 7
}

# ============================================================================
# Lambda Permission - Allow API Gateway to invoke Lambda
# ============================================================================

resource "aws_lambda_permission" "apigw" {
  statement_id  = "AllowAPIGatewayInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.api.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.main.execution_arn}/*/*"

  # Resource-based Lambda permissions live on the function itself, not in
  # Terraform state in a way that survives the function being replaced.
  # When aws_lambda_function.api gets deleted+recreated (e.g. any change
  # that forces replacement, like switching zip->image did), the old
  # permission is gone with it - but Terraform doesn't know that unless
  # told explicitly, since function_name (a name, not an ID) still
  # "matches" from its perspective. Without this, API Gateway silently
  # loses invoke permission and every request 500s with zero Lambda logs
  # (API Gateway can't even reach the function to log anything).
  lifecycle {
    replace_triggered_by = [aws_lambda_function.api]
  }
}
