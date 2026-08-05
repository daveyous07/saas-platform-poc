"""
Application Configuration
Loads environment variables and sets up application config
"""

import os
from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    # Application
    app_name: str = "Multi-Tenant SaaS Platform"
    app_version: str = "1.0.0"
    environment: str = os.getenv("ENVIRONMENT", "dev")
    debug: bool = environment == "dev"

    # AWS Configuration
    aws_region: str = os.getenv("AWS_REGION", "us-east-1")

    # Cognito Configuration
    cognito_region: str = os.getenv("COGNITO_REGION", aws_region)
    cognito_user_pool_id: str = os.getenv("COGNITO_USER_POOL_ID", "")
    cognito_client_id: str = os.getenv("COGNITO_CLIENT_ID", "")
    cognito_domain: str = os.getenv("COGNITO_DOMAIN", "")

    # JWT Configuration
    jwt_algorithm: str = "RS256"
    jwt_expiration_hours: int = 1

    # DynamoDB Configuration
    dynamodb_products_table: str = os.getenv("DYNAMODB_PRODUCTS_TABLE", "saas-platform-products-dev")
    dynamodb_inventory_table: str = os.getenv("DYNAMODB_INVENTORY_TABLE", "saas-platform-inventory-dev")
    dynamodb_webhook_events_table: str = os.getenv("DYNAMODB_WEBHOOK_EVENTS_TABLE", "saas-platform-webhook-events-dev")
    dynamodb_tenant_config_table: str = os.getenv("DYNAMODB_TENANT_CONFIG_TABLE", "saas-platform-tenant-config-dev")
    dynamodb_feature_flags_table: str = os.getenv("DYNAMODB_FEATURE_FLAGS_TABLE", "saas-platform-feature-flags-dev")

    # RDS Configuration
    rds_host: str = os.getenv("RDS_HOST", "")
    rds_port: int = int(os.getenv("RDS_PORT", "5432"))
    rds_database: str = os.getenv("RDS_DATABASE", "saasdb")
    rds_user: str = os.getenv("RDS_USER", "postgres")
    rds_password: str = os.getenv("RDS_PASSWORD", "")

    # S3 Configuration
    s3_bucket: str = os.getenv("S3_BUCKET", "")

    # CORS Configuration
    # NOTE: stored as comma-separated strings, not list[...]. pydantic-
    # settings tries to JSON-decode env vars for list-typed fields before
    # any validator runs, which breaks on plain comma-separated values like
    # "coffee-corner,tech-haven,pet-paradise". Use the *_list properties
    # below to get parsed lists.
    cors_origins: str = "http://localhost:3000,http://localhost:8000,http://localhost:8080"

    # Security
    allowed_tenants: str = "coffee-corner,tech-haven,pet-paradise"
    allowed_roles: str = "SUPER_ADMIN,TENANT_ADMIN,MANAGER,STAFF,CUSTOMER"

    @property
    def cors_origins_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def allowed_tenants_list(self) -> list[str]:
        return [item.strip() for item in self.allowed_tenants.split(",") if item.strip()]

    @property
    def allowed_roles_list(self) -> list[str]:
        return [item.strip() for item in self.allowed_roles.split(",") if item.strip()]

    class Config:
        case_sensitive = False
        env_file = ".env"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()
