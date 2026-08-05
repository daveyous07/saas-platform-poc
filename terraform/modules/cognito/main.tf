# Cognito Module - Authentication and User Management
# Creates Cognito User Pool with multi-tenant support

# ============================================================================
# Cognito User Pool
# ============================================================================
# Manages user authentication and stores custom attributes

resource "aws_cognito_user_pool" "main" {
  name = "${var.project_name}-user-pool-${var.environment}"

  # User attributes
  schema {
    name                     = "email"
    attribute_data_type      = "String"
    mutable                  = true
    required                 = true
    developer_only_attribute = false
  }

  schema {
    name                     = "name"
    attribute_data_type      = "String"
    mutable                  = true
    required                 = false
    developer_only_attribute = false
  }

  # Custom attributes for multi-tenancy
  # NOTE: AWS Cognito does not allow required=true on custom (developer-
  # defined) attributes - that's only valid for standard attributes like
  # email. Presence of tenant_id/role is enforced by the application at
  # user-creation time instead (see scripts/seed_cognito_users.py and the
  # admin user-creation flow).
  schema {
    name                     = "tenant_id"
    attribute_data_type      = "String"
    mutable                  = false # Immutable after creation (security)
    required                 = false
    developer_only_attribute = false
  }

  schema {
    name                     = "role"
    attribute_data_type      = "String"
    mutable                  = true # Admin can change roles
    required                 = false
    developer_only_attribute = false
  }

  schema {
    name                     = "store_name"
    attribute_data_type      = "String"
    mutable                  = true
    required                 = false
    developer_only_attribute = false
  }

  # Password policy
  password_policy {
    minimum_length                   = 12
    require_lowercase                = true
    require_numbers                  = true
    require_symbols                  = true
    require_uppercase                = true
    temporary_password_validity_days = 3
  }

  # Email settings
  email_configuration {
    email_sending_account = "COGNITO_DEFAULT" # Free tier: 50 emails/day
  }

  # MFA (optional for free tier)
  mfa_configuration = "OFF" # Set to "OPTIONAL" or "REQUIRED" in production

  # Account recovery
  account_recovery_setting {
    recovery_mechanism {
      priority = 1
      name     = "verified_email"
    }
  }

  # Deletion protection
  deletion_protection = "INACTIVE" # Enable in production

  tags = {
    Name = "${var.project_name}-user-pool"
  }

  # Cognito's schema (custom attributes) is immutable after pool creation -
  # AWS rejects any UpdateUserPool call that touches it. The AWS provider
  # sometimes computes a spurious diff on this block anyway, which then
  # fails at apply time. Since schema is fixed at creation, tell Terraform
  # to never attempt to reconcile drift on it.
  lifecycle {
    ignore_changes = [schema]
  }
}

# ============================================================================
# Cognito App Client
# ============================================================================
# Frontend application credentials for login

resource "aws_cognito_user_pool_client" "app" {
  name                = "${var.project_name}-app-client-${var.environment}"
  user_pool_id        = aws_cognito_user_pool.main.id
  generate_secret     = true
  explicit_auth_flows = ["ALLOW_USER_PASSWORD_AUTH", "ALLOW_REFRESH_TOKEN_AUTH"]

  # Token validity
  token_validity_units {
    access_token  = "hours"
    id_token      = "hours"
    refresh_token = "days"
  }

  access_token_validity  = 1  # 1 hour
  id_token_validity      = 1  # 1 hour
  refresh_token_validity = 30 # 30 days

  # OIDC Configuration
  allowed_oauth_flows                  = ["code", "implicit"]
  allowed_oauth_flows_user_pool_client = true
  allowed_oauth_scopes                 = ["openid", "email", "profile"]

  # Callback URLs (where users redirect after login)
  callback_urls = [
    "http://localhost:3000/callback",
    "http://localhost:8000/callback"
  ]

  # Logout URLs
  logout_urls = [
    "http://localhost:3000/logout",
    "http://localhost:8000/logout"
  ]

  # Read and write attributes
  read_attributes = [
    "email",
    "name",
    "custom:tenant_id",
    "custom:role",
    "custom:store_name"
  ]

  write_attributes = [
    "email",
    "name",
    "custom:store_name"
  ]

  # Prevent user existence errors (security best practice)
  prevent_user_existence_errors = "LEGACY"
}

# ============================================================================
# Google OAuth Identity Provider
# ============================================================================
# Allows users to login with Google

resource "aws_cognito_identity_provider" "google" {
  count = var.google_client_id != "" ? 1 : 0

  user_pool_id  = aws_cognito_user_pool.main.id
  provider_name = "Google"
  provider_type = "Google"

  provider_details = {
    client_id        = var.google_client_id
    client_secret    = var.google_client_secret
    authorize_scopes = "email openid profile"
  }

  attribute_mapping = {
    email       = "email"
    name        = "name"
    picture     = "picture"
    given_name  = "given_name"
    family_name = "family_name"
  }
}

# ============================================================================
# GitHub OAuth - NOT natively supported by Cognito
# ============================================================================
# Cognito only supports these provider_type values: SAML, Facebook, Google,
# LoginWithAmazon, SignInWithApple, OIDC. GitHub's OAuth implementation is
# not OIDC-compliant for regular user login (GitHub only added OIDC for
# GitHub Actions workflow tokens, not consumer login), so there is no
# native "GitHub" provider_type here.
#
# To support "Login with GitHub" you'd need a broker: either a Lambda-backed
# custom OIDC provider that wraps GitHub's OAuth flow, or a third-party
# identity bridge (e.g. Auth0, a small OIDC-shim service). Out of scope for
# this POC — Google and Microsoft below are both real OIDC providers and
# work natively.

# ============================================================================
# Microsoft Entra ID (Azure AD) Identity Provider
# ============================================================================
# Allows users to login with Microsoft

resource "aws_cognito_identity_provider" "microsoft" {
  count = var.microsoft_client_id != "" ? 1 : 0

  user_pool_id  = aws_cognito_user_pool.main.id
  provider_name = "Microsoft"
  provider_type = "OIDC"

  provider_details = {
    client_id        = var.microsoft_client_id
    client_secret    = var.microsoft_client_secret
    authorize_scopes = "openid profile email"

    # Microsoft OIDC endpoints
    oidc_issuer       = "https://login.microsoftonline.com/common/v2.0"
    authorize_url     = "https://login.microsoftonline.com/common/oauth2/v2.0/authorize"
    token_url         = "https://login.microsoftonline.com/common/oauth2/v2.0/token"
    userinfo_endpoint = "https://graph.microsoft.com/oidc/userinfo"
    jwks_uri          = "https://login.microsoftonline.com/common/discovery/v2.0/keys"
  }

  attribute_mapping = {
    email       = "email"
    name        = "name"
    picture     = "picture"
    given_name  = "given_name"
    family_name = "family_name"
  }
}

# ============================================================================
# User Pool Domain (for hosted UI)
# ============================================================================
# Optional: Enables Cognito hosted login UI

resource "aws_cognito_user_pool_domain" "main" {
  domain       = "${var.project_name}-${data.aws_caller_identity.current.account_id}"
  user_pool_id = aws_cognito_user_pool.main.id
}

# ============================================================================
# Data Sources
# ============================================================================

data "aws_caller_identity" "current" {}
