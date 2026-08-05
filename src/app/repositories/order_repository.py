"""
Order Repository
RDS PostgreSQL access for order operations
"""

import logging
from typing import List, Optional
from datetime import datetime

from sqlalchemy.orm import Session
from sqlalchemy import desc

from src.app.models.order import Order, OrderItem, OrderStatus, Customer
from src.app.schemas.order import OrderCreateRequest

logger = logging.getLogger(__name__)


class OrderRepository:
    """RDS access for orders"""

    def __init__(self, db: Session):
        self.db = db

    def create_order(
        self,
        tenant_id: str,
        customer_id: str,
        total_amount: float,
        currency: str = "USD",
        notes: Optional[str] = None,
    ) -> Order:
        """
        Create new order

        Args:
            tenant_id: Tenant identifier
            customer_id: Customer UUID
            total_amount: Total order amount
            currency: Currency code
            notes: Optional order notes

        Returns:
            Created order
        """
        try:
            logger.info(f"Creating order for tenant {tenant_id}")

            order = Order(
                tenant_id=tenant_id,
                customer_id=customer_id,
                total_amount=total_amount,
                currency=currency,
                notes=notes,
                status=OrderStatus.PENDING,
            )

            self.db.add(order)
            self.db.commit()
            self.db.refresh(order)

            logger.info(f"Order created: {order.order_id}")
            return order

        except Exception as e:
            self.db.rollback()
            logger.error(f"Error creating order: {e}")
            raise

    def get_order(self, tenant_id: str, order_id: str) -> Optional[Order]:
        """
        Get order by ID

        Args:
            tenant_id: Tenant identifier
            order_id: Order ID

        Returns:
            Order or None
        """
        try:
            order = (
                self.db.query(Order)
                .filter(Order.tenant_id == tenant_id, Order.order_id == order_id)
                .first()
            )

            return order

        except Exception as e:
            logger.error(f"Error getting order: {e}")
            raise

    def list_orders(
        self,
        tenant_id: str,
        status: Optional[OrderStatus] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[List[Order], int]:
        """
        List orders for tenant

        Args:
            tenant_id: Tenant identifier
            status: Filter by status (optional)
            limit: Max results
            offset: Pagination offset

        Returns:
            Tuple of (orders, total_count)
        """
        try:
            query = self.db.query(Order).filter(Order.tenant_id == tenant_id)

            if status:
                query = query.filter(Order.status == status)

            total = query.count()

            orders = (
                query.order_by(desc(Order.created_at))
                .limit(limit)
                .offset(offset)
                .all()
            )

            return orders, total

        except Exception as e:
            logger.error(f"Error listing orders: {e}")
            raise

    def update_order_status(
        self,
        tenant_id: str,
        order_id: str,
        status: OrderStatus,
    ) -> Optional[Order]:
        """
        Update order status

        Args:
            tenant_id: Tenant identifier
            order_id: Order ID
            status: New status

        Returns:
            Updated order
        """
        try:
            order = (
                self.db.query(Order)
                .filter(Order.tenant_id == tenant_id, Order.order_id == order_id)
                .first()
            )

            if not order:
                return None

            order.status = status
            order.updated_at = datetime.utcnow()

            self.db.commit()
            self.db.refresh(order)

            logger.info(f"Order {order_id} status updated to {status}")
            return order

        except Exception as e:
            self.db.rollback()
            logger.error(f"Error updating order: {e}")
            raise

    def add_order_items(
        self,
        order_id: str,
        items: List[dict],
    ) -> List[OrderItem]:
        """
        Add items to order

        Args:
            order_id: Order ID
            items: List of item dicts with product_id, quantity, unit_price

        Returns:
            Created order items
        """
        try:
            order_items = []

            for item in items:
                order_item = OrderItem(
                    order_id=order_id,
                    product_id=item["product_id"],
                    product_name=item["product_name"],
                    quantity=item["quantity"],
                    unit_price=item["unit_price"],
                    total_price=item["quantity"] * item["unit_price"],
                )
                order_items.append(order_item)
                self.db.add(order_item)

            self.db.commit()

            for item in order_items:
                self.db.refresh(item)

            logger.info(f"Added {len(order_items)} items to order {order_id}")
            return order_items

        except Exception as e:
            self.db.rollback()
            logger.error(f"Error adding order items: {e}")
            raise


def get_order_repository(db: Session) -> OrderRepository:
    """Get order repository with DB session"""
    return OrderRepository(db)
