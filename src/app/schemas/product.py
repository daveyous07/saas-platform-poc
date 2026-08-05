"""
Product Schemas
Pydantic models for product API requests and responses
"""

from typing import Optional, List
from pydantic import BaseModel, Field


class ProductCreate(BaseModel):
    """Create product request"""

    name: str = Field(..., min_length=1, max_length=255, description="Product name")
    description: str = Field(..., min_length=1, max_length=2000, description="Product description")
    price: int = Field(..., gt=0, description="Price in cents (e.g., 1000 = $10.00)")
    category_id: str = Field(..., min_length=1, max_length=50, description="Category identifier")
    image_url: Optional[str] = Field(None, max_length=500, description="S3 URL to product image")

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Espresso",
                "description": "Single shot espresso",
                "price": 250,  # $2.50
                "category_id": "coffee",
                "image_url": "s3://bucket/espresso.jpg",
            }
        }


class ProductUpdate(BaseModel):
    """Update product request"""

    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Product name")
    description: Optional[str] = Field(None, min_length=1, max_length=2000, description="Product description")
    price: Optional[int] = Field(None, gt=0, description="Price in cents")
    category_id: Optional[str] = Field(None, min_length=1, max_length=50, description="Category identifier")
    image_url: Optional[str] = Field(None, max_length=500, description="S3 URL to product image")

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Double Espresso",
                "price": 350,  # $3.50
            }
        }


class ProductResponse(BaseModel):
    """Product response"""

    product_id: str = Field(..., description="Product ID")
    tenant_id: str = Field(..., description="Tenant ID")
    name: str = Field(..., description="Product name")
    description: str = Field(..., description="Product description")
    price: int = Field(..., description="Price in cents")
    category_id: str = Field(..., description="Category ID")
    image_url: str = Field(default="", description="Product image URL")
    is_active: bool = Field(default=True, description="Active status")
    created_at: str = Field(..., description="Creation timestamp")
    updated_at: str = Field(..., description="Last update timestamp")

    class Config:
        json_schema_extra = {
            "example": {
                "product_id": "prod-abc123",
                "tenant_id": "coffee-corner",
                "name": "Espresso",
                "description": "Single shot espresso",
                "price": 250,
                "category_id": "coffee",
                "image_url": "s3://bucket/espresso.jpg",
                "is_active": True,
                "created_at": "2026-08-05T12:00:00+00:00",
                "updated_at": "2026-08-05T12:00:00+00:00",
            }
        }


class ProductListResponse(BaseModel):
    """List products response"""

    items: List[ProductResponse] = Field(..., description="List of products")
    count: int = Field(..., description="Number of items in this response")
    last_evaluated_key: Optional[dict] = Field(None, description="Pagination token")

    class Config:
        json_schema_extra = {
            "example": {
                "items": [
                    {
                        "product_id": "prod-abc123",
                        "tenant_id": "coffee-corner",
                        "name": "Espresso",
                        "description": "Single shot espresso",
                        "price": 250,
                        "category_id": "coffee",
                        "is_active": True,
                        "created_at": "2026-08-05T12:00:00+00:00",
                        "updated_at": "2026-08-05T12:00:00+00:00",
                    }
                ],
                "count": 1,
                "last_evaluated_key": None,
            }
        }
