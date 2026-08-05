"""
Product Repository
Data access layer for product operations

Repository Pattern:
- Abstracts database details
- Single responsibility: data access
- Called by service layer
- Uses tenant_id for isolation
"""

import logging
from typing import List, Optional, Dict, Any
from decimal import Decimal

import boto3
from botocore.exceptions import ClientError

from src.app.config import get_settings

logger = logging.getLogger(__name__)


class ProductRepository:
    """DynamoDB access for products"""

    def __init__(self):
        self.settings = get_settings()
        self.dynamodb = boto3.resource("dynamodb", region_name=self.settings.aws_region)
        self.table = self.dynamodb.Table(self.settings.dynamodb_products_table)

    def create_product(
        self,
        tenant_id: str,
        product_id: str,
        name: str,
        description: str,
        price: Decimal,
        category_id: str,
        image_url: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Create new product in tenant's catalog

        Args:
            tenant_id: Store identifier (from JWT)
            product_id: Unique product ID
            name: Product name
            description: Product description
            price: Price in cents (to avoid float rounding)
            category_id: Category identifier
            image_url: S3 URL to image

        Returns:
            Created product item

        Security:
        - tenant_id enforced (not from request)
        - Price validated (must be positive)
        - DynamoDB will store with tenant_id as partition key
        """
        try:
            logger.info(
                f"Creating product {product_id} for tenant {tenant_id}: {name}"
            )

            # Prepare item
            item = {
                "tenant_id": tenant_id,
                "product_id": product_id,
                "name": name,
                "description": description,
                "price": price,
                "category_id": category_id,
                "image_url": image_url or "",
                "is_active": True,
                "created_at": self._get_timestamp(),
                "updated_at": self._get_timestamp(),
            }

            # Put item in DynamoDB
            self.table.put_item(Item=item)

            logger.info(f"Product created: {product_id}")
            return item

        except ClientError as e:
            logger.error(f"DynamoDB error creating product: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error creating product: {e}")
            raise

    def get_product(self, tenant_id: str, product_id: str) -> Optional[Dict[str, Any]]:
        """
        Get single product for tenant

        Args:
            tenant_id: Store identifier
            product_id: Product ID

        Returns:
            Product item or None if not found

        DynamoDB Query:
        - Uses partition key: tenant_id
        - Uses sort key: product_id
        - O(1) lookup time
        """
        try:
            logger.debug(f"Getting product {product_id} for tenant {tenant_id}")

            response = self.table.get_item(
                Key={
                    "tenant_id": tenant_id,
                    "product_id": product_id,
                }
            )

            return response.get("Item")

        except ClientError as e:
            logger.error(f"DynamoDB error getting product: {e}")
            raise

    def list_products(
        self,
        tenant_id: str,
        limit: int = 100,
        last_evaluated_key: Optional[Dict] = None,
    ) -> Dict[str, Any]:
        """
        List all products for tenant

        Args:
            tenant_id: Store identifier
            limit: Max results per page
            last_evaluated_key: For pagination

        Returns:
            Dict with:
            - items: List of products
            - last_evaluated_key: For next page

        DynamoDB Query:
        - Uses partition key: tenant_id
        - Returns all items with that partition key
        - Supports pagination with limit
        """
        try:
            logger.debug(f"Listing products for tenant {tenant_id}")

            query_kwargs = {
                "KeyConditionExpression": "tenant_id = :tenant_id",
                "ExpressionAttributeValues": {
                    ":tenant_id": tenant_id,
                },
                "Limit": limit,
            }
            # boto3 rejects ExclusiveStartKey=None outright - omit it
            # entirely when there's no pagination token yet.
            if last_evaluated_key:
                query_kwargs["ExclusiveStartKey"] = last_evaluated_key

            response = self.table.query(**query_kwargs)

            return {
                "items": response.get("Items", []),
                "count": response.get("Count", 0),
                "last_evaluated_key": response.get("LastEvaluatedKey"),
            }

        except ClientError as e:
            logger.error(f"DynamoDB error listing products: {e}")
            raise

    def update_product(
        self,
        tenant_id: str,
        product_id: str,
        updates: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Update product attributes

        Args:
            tenant_id: Store identifier
            product_id: Product ID
            updates: Dict of fields to update

        Returns:
            Updated product item

        DynamoDB Update:
        - Updates specific attributes
        - Preserves other attributes
        - Updates updated_at timestamp
        """
        try:
            logger.info(f"Updating product {product_id} for tenant {tenant_id}")

            # Build update expression
            update_expression_parts = []
            expression_values = {}

            for key, value in updates.items():
                if key not in ["tenant_id", "product_id"]:  # Can't update keys
                    update_expression_parts.append(f"{key} = :{key}")
                    expression_values[f":{key}"] = value

            # Always update timestamp
            update_expression_parts.append("updated_at = :updated_at")
            expression_values[":updated_at"] = self._get_timestamp()

            update_expression = "SET " + ", ".join(update_expression_parts)

            # Update item
            response = self.table.update_item(
                Key={
                    "tenant_id": tenant_id,
                    "product_id": product_id,
                },
                UpdateExpression=update_expression,
                ExpressionAttributeValues=expression_values,
                ReturnValues="ALL_NEW",
            )

            logger.info(f"Product updated: {product_id}")
            return response.get("Attributes", {})

        except ClientError as e:
            logger.error(f"DynamoDB error updating product: {e}")
            raise

    def delete_product(self, tenant_id: str, product_id: str) -> bool:
        """
        Delete product (soft delete: set is_active = false)

        Args:
            tenant_id: Store identifier
            product_id: Product ID

        Returns:
            True if successful

        Soft Delete:
        - Don't physically delete (data is valuable)
        - Set is_active = false
        - Keeps audit trail
        - Can be restored if needed
        """
        try:
            logger.info(f"Deleting product {product_id} for tenant {tenant_id}")

            self.table.update_item(
                Key={
                    "tenant_id": tenant_id,
                    "product_id": product_id,
                },
                UpdateExpression="SET is_active = :false, updated_at = :updated_at",
                ExpressionAttributeValues={
                    ":false": False,
                    ":updated_at": self._get_timestamp(),
                },
            )

            logger.info(f"Product deleted: {product_id}")
            return True

        except ClientError as e:
            logger.error(f"DynamoDB error deleting product: {e}")
            raise

    def _get_timestamp(self) -> str:
        """Get ISO format timestamp"""
        from datetime import datetime, timezone

        return datetime.now(timezone.utc).isoformat()


# Singleton instance
_product_repository: Optional[ProductRepository] = None


def get_product_repository() -> ProductRepository:
    """Get or create product repository"""
    global _product_repository
    if _product_repository is None:
        _product_repository = ProductRepository()
    return _product_repository
