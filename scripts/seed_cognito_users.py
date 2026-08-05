#!/usr/bin/env python3
"""
Seed Cognito User Pool with test users

This script creates test users for each tenant to demonstrate multi-tenant authentication.

Tenants and Users:
- Coffee Corner
  - admin@coffee.com (TENANT_ADMIN)
  - manager@coffee.com (MANAGER)
  - staff@coffee.com (STAFF)

- Tech Haven
  - admin@tech.com (TENANT_ADMIN)
  - manager@tech.com (MANAGER)
  - staff@tech.com (STAFF)

- Pet Paradise
  - admin@pet.com (TENANT_ADMIN)
  - staff@pet.com (STAFF)

Usage:
    python scripts/seed_cognito_users.py \
        --user-pool-id us-east-1_abcd1234 \
        --region us-east-1 \
        --password "TempPassword123!"

After running:
1. User receives temporary password via email
2. On first login, must change password
3. New password becomes active
"""

import argparse
import logging
import json
from typing import Dict, List

import boto3
from botocore.exceptions import ClientError

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


class CognitoUserSeeder:
    """Seeds Cognito User Pool with test users"""

    def __init__(self, user_pool_id: str, region: str):
        self.user_pool_id = user_pool_id
        self.region = region
        self.cognito = boto3.client("cognito-idp", region_name=region)

    def create_user(
        self,
        email: str,
        temporary_password: str,
        tenant_id: str,
        role: str,
        store_name: str,
    ) -> bool:
        """
        Create user in Cognito User Pool

        Args:
            email: User email
            temporary_password: Temporary password
            tenant_id: Tenant identifier
            role: User role (TENANT_ADMIN, MANAGER, STAFF, CUSTOMER)
            store_name: Store name

        Returns:
            True if successful
        """
        try:
            logger.info(f"Creating user: {email} ({role}) for tenant {tenant_id}")

            response = self.cognito.admin_create_user(
                UserPoolId=self.user_pool_id,
                Username=email,
                TemporaryPassword=temporary_password,
                MessageAction="SUPPRESS",  # Don't send email (test environment)
                UserAttributes=[
                    {"Name": "email", "Value": email},
                    {"Name": "email_verified", "Value": "true"},
                    {"Name": "custom:tenant_id", "Value": tenant_id},
                    {"Name": "custom:role", "Value": role},
                    {"Name": "custom:store_name", "Value": store_name},
                ],
            )

            user_id = response["User"]["Username"]
            logger.info(f"✓ User created: {email} (ID: {user_id})")
            return True

        except ClientError as e:
            if e.response["Error"]["Code"] == "UsernameExistsException":
                logger.warning(f"User already exists: {email}")
                return True  # Not a failure
            else:
                logger.error(f"Failed to create user {email}: {e}")
                return False
        except Exception as e:
            logger.error(f"Unexpected error creating user {email}: {e}")
            return False

    def seed_all_users(self, temporary_password: str) -> Dict[str, List[str]]:
        """
        Seed all test users

        Returns:
            Dict with created users per tenant
        """
        users_config = {
            "coffee-corner": {
                "store_name": "Coffee Corner",
                "users": [
                    ("admin@coffee.com", "TENANT_ADMIN"),
                    ("manager@coffee.com", "MANAGER"),
                    ("staff@coffee.com", "STAFF"),
                ],
            },
            "tech-haven": {
                "store_name": "Tech Haven",
                "users": [
                    ("admin@tech.com", "TENANT_ADMIN"),
                    ("manager@tech.com", "MANAGER"),
                    ("staff@tech.com", "STAFF"),
                ],
            },
            "pet-paradise": {
                "store_name": "Pet Paradise",
                "users": [
                    ("admin@pet.com", "TENANT_ADMIN"),
                    ("staff@pet.com", "STAFF"),
                ],
            },
        }

        created_users = {}

        for tenant_id, config in users_config.items():
            logger.info(f"\n{'='*60}")
            logger.info(f"Seeding {config['store_name']} ({tenant_id})")
            logger.info(f"{'='*60}")

            created_users[tenant_id] = []

            for email, role in config["users"]:
                success = self.create_user(
                    email=email,
                    temporary_password=temporary_password,
                    tenant_id=tenant_id,
                    role=role,
                    store_name=config["store_name"],
                )

                if success:
                    created_users[tenant_id].append(email)

        return created_users

    def print_summary(self, created_users: Dict[str, List[str]], password: str):
        """Print summary of created users"""
        logger.info(f"\n{'='*60}")
        logger.info("SEED COMPLETE")
        logger.info(f"{'='*60}\n")

        total_users = sum(len(users) for users in created_users.values())
        logger.info(f"Created {total_users} test users\n")

        logger.info("TEST USERS:")
        logger.info("─" * 60)

        for tenant_id, users in created_users.items():
            logger.info(f"\n{tenant_id.upper()}")
            for user in users:
                logger.info(f"  • {user}")

        logger.info(f"\n{'─' * 60}")
        logger.info(f"Temporary Password: {password}")
        logger.info("Users must change password on first login")
        logger.info(f"{'─' * 60}\n")

        logger.info("TESTING AUTHENTICATION:")
        logger.info("─" * 60)
        logger.info("1. Get Cognito domain:")
        logger.info(f"   aws cognito-idp describe-user-pool-domain \\")
        logger.info(f"     --domain saas-platform-{region} \\")
        logger.info(f"     --region {self.region}")
        logger.info("\n2. Login at Cognito hosted UI:")
        logger.info("   https://<domain>.auth.us-east-1.amazoncognito.com/login?")
        logger.info("   response_type=code&client_id=<client-id>&redirect_uri=...")
        logger.info("\n3. Or use CLI:")
        logger.info("   aws cognito-idp admin-initiate-auth \\")
        logger.info("     --user-pool-id <pool-id> \\")
        logger.info("     --client-id <client-id> \\")
        logger.info("     --auth-flow ADMIN_NO_SRP_AUTH \\")
        logger.info("     --auth-parameters USERNAME=admin@coffee.com,PASSWORD=<password>")
        logger.info(f"{'─' * 60}\n")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Seed Cognito User Pool with test users",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    parser.add_argument(
        "--user-pool-id",
        required=True,
        help="Cognito User Pool ID",
    )
    parser.add_argument(
        "--region",
        default="us-east-1",
        help="AWS region (default: us-east-1)",
    )
    parser.add_argument(
        "--password",
        default="TempPassword123!",
        help="Temporary password for users (default: TempPassword123!)",
    )

    args = parser.parse_args()

    logger.info(f"Seeding Cognito User Pool: {args.user_pool_id}")
    logger.info(f"Region: {args.region}\n")

    seeder = CognitoUserSeeder(
        user_pool_id=args.user_pool_id,
        region=args.region,
    )

    try:
        created_users = seeder.seed_all_users(temporary_password=args.password)
        seeder.print_summary(created_users, args.password)

    except Exception as e:
        logger.error(f"Failed to seed users: {e}")
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
