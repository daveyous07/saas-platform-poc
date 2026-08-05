"""
Product API Routes
REST endpoints for product management

Routes:
- GET /products - List products
- GET /products/{id} - Get product
- POST /products - Create product
- PUT /products/{id} - Update product
- DELETE /products/{id} - Delete product

All routes require authentication.
All requests filtered by tenant_id from JWT.
"""

import logging
from typing import Optional
from fastapi import APIRouter, Request, HTTPException, status, Query

from src.app.middleware.tenant import get_request_context, require_role
from src.app.services.product_service import get_product_service
from src.app.schemas.product import (
    ProductCreate,
    ProductUpdate,
    ProductResponse,
    ProductListResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/products",
    tags=["products"],
    responses={
        401: {"description": "Unauthorized"},
        403: {"description": "Forbidden"},
        404: {"description": "Not found"},
        500: {"description": "Internal server error"},
    },
)


@router.get("", response_model=ProductListResponse)
async def list_products(
    request: Request,
    limit: int = Query(100, ge=1, le=100, description="Max results"),
    last_key: Optional[str] = Query(None, description="Pagination token"),
):
    """
    List all products for tenant

    Returns paginated list of products for the authenticated user's tenant.
    Only returns products for user's tenant (tenant isolation).

    Args:
        limit: Max results per page (1-100)
        last_key: Pagination token for next page

    Returns:
        ProductListResponse with items and pagination info
    """
    try:
        context = get_request_context(request)
        logger.info(
            f"[{context.correlation_id}] Listing products for tenant {context.tenant_id}"
        )

        service = get_product_service()

        # Convert pagination token if provided
        last_evaluated_key = None
        if last_key:
            import json
            import base64

            try:
                last_evaluated_key = json.loads(base64.b64decode(last_key))
            except Exception as e:
                logger.warning(f"Invalid pagination token: {e}")

        result = service.list_products(
            context=context,
            limit=limit,
            last_evaluated_key=last_evaluated_key,
        )

        # Encode pagination token
        if result["last_evaluated_key"]:
            import json
            import base64

            result["last_evaluated_key"] = base64.b64encode(
                json.dumps(result["last_evaluated_key"]).encode()
            ).decode()

        return ProductListResponse(**result)

    except Exception as e:
        logger.error(f"Error listing products: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list products",
        )


@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(request: Request, product_id: str):
    """
    Get product by ID

    Returns product details for authenticated user's tenant.

    Args:
        product_id: Product ID

    Returns:
        ProductResponse with product details
    """
    try:
        context = get_request_context(request)
        logger.info(
            f"[{context.correlation_id}] Getting product {product_id} "
            f"for tenant {context.tenant_id}"
        )

        service = get_product_service()
        product = service.get_product(context=context, product_id=product_id)

        return ProductResponse(**product)

    except ValueError as e:
        logger.warning(f"Product not found: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Error getting product: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get product",
        )


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
@require_role("TENANT_ADMIN", "MANAGER")
async def create_product(request: Request, payload: ProductCreate):
    """
    Create new product

    Creates new product in authenticated user's tenant.
    Only TENANT_ADMIN and MANAGER roles allowed.

    Args:
        payload: ProductCreate with product details

    Returns:
        ProductResponse with created product
    """
    try:
        context = get_request_context(request)
        logger.info(
            f"[{context.correlation_id}] Creating product '{payload.name}' "
            f"for tenant {context.tenant_id}"
        )

        service = get_product_service()
        product = service.create_product(
            context=context,
            name=payload.name,
            description=payload.description,
            price=payload.price,
            category_id=payload.category_id,
            image_url=payload.image_url,
        )

        logger.info(
            f"[{context.correlation_id}] Product created: {product['product_id']}"
        )

        return ProductResponse(**product)

    except PermissionError as e:
        logger.warning(f"Permission denied: {e}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e),
        )
    except ValueError as e:
        logger.warning(f"Validation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Error creating product: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create product",
        )


@router.put("/{product_id}", response_model=ProductResponse)
@require_role("TENANT_ADMIN", "MANAGER")
async def update_product(request: Request, product_id: str, payload: ProductUpdate):
    """
    Update product

    Updates product in authenticated user's tenant.
    Only TENANT_ADMIN and MANAGER roles allowed.

    Args:
        product_id: Product ID
        payload: ProductUpdate with fields to update

    Returns:
        ProductResponse with updated product
    """
    try:
        context = get_request_context(request)
        logger.info(
            f"[{context.correlation_id}] Updating product {product_id} "
            f"for tenant {context.tenant_id}"
        )

        service = get_product_service()

        # Build updates dict (exclude None values)
        updates = {k: v for k, v in payload.dict().items() if v is not None}

        if not updates:
            raise ValueError("No fields to update")

        product = service.update_product(
            context=context,
            product_id=product_id,
            updates=updates,
        )

        logger.info(
            f"[{context.correlation_id}] Product updated: {product_id}"
        )

        return ProductResponse(**product)

    except PermissionError as e:
        logger.warning(f"Permission denied: {e}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e),
        )
    except ValueError as e:
        logger.warning(f"Validation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Error updating product: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update product",
        )


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
@require_role("TENANT_ADMIN")
async def delete_product(request: Request, product_id: str):
    """
    Delete product

    Soft-deletes product (sets is_active=false).
    Only TENANT_ADMIN role allowed.

    Args:
        product_id: Product ID
    """
    try:
        context = get_request_context(request)
        logger.info(
            f"[{context.correlation_id}] Deleting product {product_id} "
            f"for tenant {context.tenant_id}"
        )

        service = get_product_service()
        service.delete_product(context=context, product_id=product_id)

        logger.info(
            f"[{context.correlation_id}] Product deleted: {product_id}"
        )

    except PermissionError as e:
        logger.warning(f"Permission denied: {e}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e),
        )
    except ValueError as e:
        logger.warning(f"Product not found: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Error deleting product: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete product",
        )
