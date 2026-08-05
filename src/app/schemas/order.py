"""Order Schemas"""

from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, Field
from decimal import Decimal


class OrderItemCreate(BaseModel):
    """Order item in create request"""

    product_id: str = Field(..., description="Product ID from DynamoDB")
    product_name: str = Field(..., description="Product name")
    quantity: int = Field(..., gt=0, description="Quantity")
    unit_price: Decimal = Field(..., gt=0, description="Price per unit")


class OrderCreateRequest(BaseModel):
    """Create order request"""

    customer_id: str = Field(..., description="Customer UUID")
    items: List[OrderItemCreate] = Field(..., min_items=1, description="Order items")
    notes: Optional[str] = Field(None, description="Order notes")


class OrderItemResponse(BaseModel):
    """Order item response"""

    product_id: str
    product_name: str
    quantity: int
    unit_price: Decimal
    total_price: Decimal


class OrderResponse(BaseModel):
    """Order response"""

    order_id: str
    tenant_id: str
    customer_id: str
    total_amount: Decimal
    currency: str
    status: str
    items: List[OrderItemResponse]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
