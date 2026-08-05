# DynamoDB Module - NoSQL Database for fast data access
# Creates tables for products, inventory, webhooks, tenant config, feature flags

# ============================================================================
# Products Table
# ============================================================================
# Schema: PK=tenant_id, SK=product_id
# Stores product information per tenant

resource "aws_dynamodb_table" "products" {
  name             = "${var.project_name}-products-${var.environment}"
  billing_mode     = "PAY_PER_REQUEST"  # Free tier: on-demand pricing
  hash_key         = "tenant_id"
  range_key        = "product_id"
  stream_enabled   = true
  stream_view_type = "NEW_AND_OLD_IMAGES"

  attribute {
    name = "tenant_id"
    type = "S"  # String
  }

  attribute {
    name = "product_id"
    type = "S"
  }

  ttl {
    attribute_name = "expiration_time"
    enabled        = true
  }

  point_in_time_recovery {
    enabled = true  # Backup enabled
  }

  tags = {
    Name = "${var.project_name}-products"
  }
}

# ============================================================================
# Inventory Table
# ============================================================================
# Schema: PK=tenant_id, SK=product_id
# Tracks stock levels per product per tenant

resource "aws_dynamodb_table" "inventory" {
  name           = "${var.project_name}-inventory-${var.environment}"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "tenant_id"
  range_key      = "product_id"

  attribute {
    name = "tenant_id"
    type = "S"
  }

  attribute {
    name = "product_id"
    type = "S"
  }

  point_in_time_recovery {
    enabled = true
  }

  tags = {
    Name = "${var.project_name}-inventory"
  }
}

# ============================================================================
# Webhook Events Table
# ============================================================================
# Schema: PK=tenant_id, SK=event_id
# Stores webhook events for audit and retry logic

resource "aws_dynamodb_table" "webhook_events" {
  name           = "${var.project_name}-webhook-events-${var.environment}"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "tenant_id"
  range_key      = "event_id"

  attribute {
    name = "tenant_id"
    type = "S"
  }

  attribute {
    name = "event_id"
    type = "S"
  }

  attribute {
    name = "status"
    type = "S"
  }

  attribute {
    name = "created_at"
    type = "S"
  }

  # Global Secondary Index for querying by status
  global_secondary_index {
    name            = "status-created_at-index"
    hash_key        = "status"
    range_key       = "created_at"
    projection_type = "ALL"
  }

  # TTL: auto-delete events after 90 days
  ttl {
    attribute_name = "ttl"
    enabled        = true
  }

  point_in_time_recovery {
    enabled = true
  }

  tags = {
    Name = "${var.project_name}-webhook-events"
  }
}

# ============================================================================
# Tenant Config Table
# ============================================================================
# Schema: PK=tenant_id
# Stores tenant-specific configuration (webhook URLs, settings, features)

resource "aws_dynamodb_table" "tenant_config" {
  name           = "${var.project_name}-tenant-config-${var.environment}"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "tenant_id"

  attribute {
    name = "tenant_id"
    type = "S"
  }

  point_in_time_recovery {
    enabled = true
  }

  tags = {
    Name = "${var.project_name}-tenant-config"
  }
}

# ============================================================================
# Feature Flags Table
# ============================================================================
# Schema: PK=tenant_id, SK=flag_name
# Allows enabling/disabling features per tenant

resource "aws_dynamodb_table" "feature_flags" {
  name           = "${var.project_name}-feature-flags-${var.environment}"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "tenant_id"
  range_key      = "flag_name"

  attribute {
    name = "tenant_id"
    type = "S"
  }

  attribute {
    name = "flag_name"
    type = "S"
  }

  point_in_time_recovery {
    enabled = true
  }

  tags = {
    Name = "${var.project_name}-feature-flags"
  }
}

# ============================================================================
# Seed Data - Create initial tenant configurations
# ============================================================================
# Initializes each tenant with default configuration

resource "aws_dynamodb_table_item" "tenant_config_seed" {
  for_each = toset(var.tenants)

  table_name = aws_dynamodb_table.tenant_config.name
  hash_key   = "tenant_id"
  item = jsonencode({
    tenant_id = {
      S = each.value
    }
    store_name = {
      S = title(replace(each.value, "-", " "))
    }
    webhook_url = {
      S = ""  # Empty: store owner configures this
    }
    webhook_secret = {
      S = ""  # Empty: will be generated
    }
    currency = {
      S = "USD"
    }
    timezone = {
      S = "America/New_York"
    }
    subscription_tier = {
      S = "FREE"
    }
    features_enabled = {
      M = {
        pre_orders = {
          BOOL = false
        }
        loyalty_rewards = {
          BOOL = false
        }
        inventory_alerts = {
          BOOL = true
        }
        webhooks = {
          BOOL = true
        }
      }
    }
    created_at = {
      S = "2026-01-01T00:00:00Z"
    }
  })
}

# ============================================================================
# Seed Data - Create feature flags for each tenant
# ============================================================================

resource "aws_dynamodb_table_item" "feature_flags_seed" {
  for_each = toset(var.tenants)

  table_name = aws_dynamodb_table.feature_flags.name
  hash_key   = "tenant_id"
  range_key  = "flag_name"
  item = jsonencode({
    tenant_id = {
      S = each.value
    }
    flag_name = {
      S = "default_features"
    }
    is_enabled = {
      BOOL = true
    }
    rollout_percent = {
      N = "100"
    }
    created_at = {
      S = "2026-01-01T00:00:00Z"
    }
  })
}
