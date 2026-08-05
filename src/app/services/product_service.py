"""
Product Service
Business logic layer for product operations

Service Layer Pattern:
- Contains business rules
- Calls repositories for data access
- Called by route handlers
- Validates data before database operations
"""

import logging
import uuid
from typing import List, Optional, Dict, Any
from decimal import Decimal

from src.app.repositories.product_repository import get_product_repository
from src.app.schemas.user import RequestContext

logger = logging.getLogger(__name__)


class ProductService:
    """Business logic for product management"""

    def __init__(self):
        self.repository = get_product_repository()

    def create_product(
        self,
        context: RequestContext,
        name: str,
        description: str,
        price: int,  # Price in cents
        category_id: str,
        image_url: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Create new product in tenant's catalog

        Business Logic:
        1. Validate inputs
        2. Generate product ID
        3. Check authorization (only TENANT_ADMIN, MANAGER)
        4. Create product in DynamoDB

        Args:
            context: Request context (user, tenant_id, etc)
            name: Product name
            description: Product description
            price: Price in cents
            category_id: Category identifier
            image_url: Optional S3 URL

        Returns:
            Created product

        Raises:
            ValueError: If validation fails
            PermissionError: If insufficient role
        """
        logger.info(
            f"[{context.correlation_id}] Creating product '{name}' "
            f"for tenant {context.tenant_id}"
        )

        # Validate authorization
        allowed_roles = ["TENANT_ADMIN", "MANAGER"]
        if context.user.role not in allowed_roles:
            logger.warning(
                f"[{context.correlation_id}] User {context.user.email} "
                f"with role {context.user.role} attempted to create product"
            )
            raise PermissionError(
                f"Role {context.user.role} cannot create products"
            )

        # Validate inputs
        if not name or len(name.strip()) == 0:
            raise ValueError("Product name is required")

        if not description or len(description.strip()) == 0:
            raise ValueError("Product description is required")

        if price <= 0:
            raise ValueError("Price must be greater than 0")

        if not category_id or len(category_id.strip()) == 0:
            raise ValueError("Category ID is required")

        # Generate unique product ID
        product_id = f"prod-{uuid.uuid4().hex[:8]}"

        # Convert to Decimal for DynamoDB
        price_decimal = Decimal(str(price))

        # Create in database
        product = self.repository.create_product(
            tenant_id=context.tenant_id,
            product_id=product_id,
            name=name.strip(),
            description=description.strip(),
            price=price_decimal,
            category_id=category_id.strip(),
            image_url=image_url,
        )

        logger.info(
            f"[{context.correlation_id}] Product created: {product_id} "
            f"for tenant {context.tenant_id}"
        )

        return product

    def get_product(self, context: RequestContext, product_id: str) -> Dict[str, Any]:
        """
        Get product by ID

        Args:
            context: Request context
            product_id: Product ID

        Returns:
            Product details

        Raises:
            ValueError: If product not found
        """
        logger.debug(
            f"[{context.correlation_id}] Getting product {product_id} "
            f"for tenant {context.tenant_id}"
        )

        product = self.repository.get_product(
            tenant_id=context.tenant_id,
            product_id=product_id,
        )

        if not product:
            logger.warning(
                f"[{context.correlation_id}] Product {product_id} not found"
            )
            raise ValueError(f"Product {product_id} not found")

        return product

    def list_products(
        self,
        context: RequestContext,
        limit: int = 100,
        last_evaluated_key: Optional[Dict] = None,
    ) -> Dict[str, Any]:
        """
        List all products for tenant

        Args:
            context: Request context
            limit: Max results per page (1-100)
            last_evaluated_key: For pagination

        Returns:
            Dict with items and pagination info
        """
        logger.debug(
            f"[{context.correlation_id}] Listing products "
            f"for tenant {context.tenant_id}"
        )

        # Validate limit
        limit = max(1, min(limit, 100))

        result = self.repository.list_products(
            tenant_id=context.tenant_id,
            limit=limit,
            last_evaluated_key=last_evaluated_key,
        )

        logger.info(
            f"[{context.correlation_id}] Listed {result['count']} products "
            f"for tenant {context.tenant_id}"
        )

        return result

    def update_product(
        self,
        context: RequestContext,
        product_id: str,
        updates: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Update product

        Business Logic:
        1. Verify product exists
        2. Check authorization
        3. Validate updates
        4. Update in database

        Args:
            context: Request context
            product_id: Product ID
            updates: Fields to update

        Returns:
            Updated product
        """
        logger.info(
            f"[{context.correlation_id}] Updating product {product_id} "
            f"for tenant {context.tenant_id}"
        )

        # Check authorization
        allowed_roles = ["TENANT_ADMIN", "MANAGER"]
        if context.user.role not in allowed_roles:
            raise PermissionError(
                f"Role {context.user.role} cannot update products"
            )

        # Verify product exists
        existing = self.repository.get_product(
            tenant_id=context.tenant_id,
            product_id=product_id,
        )

        if not existing:
            raise ValueError(f"Product {product_id} not found")

        # Validate updates
        allowed_fields = ["name", "description", "price", "category_id", "image_url"]
        filtered_updates = {k: v for k, v in updates.items() if k in allowed_fields}

        if not filtered_updates:
            raise ValueError("No valid fields to update")

        # Validate specific fields
        if "price" in filtered_updates and filtered_updates["price"] <= 0:
            raise ValueError("Price must be greater than 0")

        # Update in database
        updated = self.repository.update_product(
            tenant_id=context.tenant_id,
            product_id=product_id,
            updates=filtered_updates,
        )

        logger.info(
            f"[{context.correlation_id}] Product updated: {product_id}"
        )

        return updated

    def delete_product(self, context: RequestContext, product_id: str) -> bool:
        """
        Delete product (soft delete)

        Args:
            context: Request context
            product_id: Product ID

        Returns:
            True if successful
        """
        logger.info(
            f"[{context.correlation_id}] Deleting product {product_id} "
            f"for tenant {context.tenant_id}"
        )

        # Check authorization
        if context.user.role != "TENANT_ADMIN":
            raise PermissionError(
                f"Role {context.user.role} cannot delete products"
            )

        # Verify product exists
        existing = self.repository.get_product(
            tenant_id=context.tenant_id,
            product_id=product_id,
        )

        if not existing:
            raise ValueError(f"Product {product_id} not found")

        # Delete from database
        result = self.repository.delete_product(
            tenant_id=context.tenant_id,
            product_id=product_id,
        )

        logger.info(
            f"[{context.correlation_id}] Product deleted: {product_id}"
        )

        return result


# Singleton instance
_product_service: Optional[ProductService] = None


def get_product_service() -> ProductService:
    """Get or create product service"""
    global _product_service
    if _product_service is None:
        _product_service = ProductService()
    return _product_service
