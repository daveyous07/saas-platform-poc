"""
Order Models
SQLAlchemy ORM models for orders, customers, payments, etc.

Database schema:
- orders: Main order records
- order_items: Line items per order
- customers: Customer information
- payments: Payment records
- invoices: Invoice records
- audit_logs: User action audit trail
"""

from datetime import datetime
from decimal import Decimal
from enum import Enum as PyEnum

from sqlalchemy import (
    Column,
    String,
    Integer,
    Numeric,
    DateTime,
    Boolean,
    ForeignKey,
    Text,
    Index,
    JSON,
    Enum,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declarative_base, relationship
import uuid

Base = declarative_base()


class OrderStatus(str, PyEnum):
    """Order status enumeration"""

    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    SHIPPED = "SHIPPED"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"
    REFUNDED = "REFUNDED"


class PaymentStatus(str, PyEnum):
    """Payment status enumeration"""

    PENDING = "PENDING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    REFUNDED = "REFUNDED"


class Customer(Base):
    """
    Customer model

    Represents a customer for a specific tenant.
    Multi-tenant: Each customer belongs to one tenant.

    Database isolation:
    - All queries filter by tenant_id
    - Foreign key to tenant (implicit in tenant_id)
    """

    __tablename__ = "customers"

    # Primary key
    customer_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        nullable=False,
    )

    # Tenant isolation
    tenant_id = Column(String(50), nullable=False, index=True)

    # Customer info
    email = Column(String(255), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    phone = Column(String(20))

    # Address
    address_line1 = Column(String(255))
    address_line2 = Column(String(255))
    city = Column(String(100))
    state = Column(String(50))
    postal_code = Column(String(20))
    country = Column(String(100))

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    orders = relationship("Order", back_populates="customer")

    # Indexes for query efficiency
    __table_args__ = (
        Index("idx_customer_tenant_email", "tenant_id", "email"),
        Index("idx_customer_tenant", "tenant_id"),
    )


class Order(Base):
    """
    Order model

    Represents a customer purchase.
    Contains: items, payment, delivery status, audit trail.

    Relationships:
    - Belongs to Customer
    - Has many OrderItems
    - Has Payment
    - Has Invoice
    """

    __tablename__ = "orders"

    # Primary key
    order_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        nullable=False,
    )

    # Tenant isolation
    tenant_id = Column(String(50), nullable=False, index=True)

    # Foreign keys
    customer_id = Column(
        UUID(as_uuid=True),
        ForeignKey("customers.customer_id", ondelete="CASCADE"),
        nullable=False,
    )

    # Order details
    total_amount = Column(Numeric(10, 2), nullable=False)
    currency = Column(String(3), default="USD", nullable=False)
    status = Column(Enum(OrderStatus), default=OrderStatus.PENDING, nullable=False)
    notes = Column(Text)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    customer = relationship("Customer", back_populates="orders")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    payment = relationship("Payment", uselist=False, back_populates="order")
    invoice = relationship("Invoice", uselist=False, back_populates="order")

    # Indexes
    __table_args__ = (
        Index("idx_order_tenant_status", "tenant_id", "status"),
        Index("idx_order_tenant_date", "tenant_id", "created_at"),
        Index("idx_order_customer", "customer_id"),
    )


class OrderItem(Base):
    """
    Order Item model

    Line item in an order.
    Records product details at time of order (product data may change).
    """

    __tablename__ = "order_items"

    # Primary key
    order_item_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        nullable=False,
    )

    # Foreign key
    order_id = Column(
        UUID(as_uuid=True),
        ForeignKey("orders.order_id", ondelete="CASCADE"),
        nullable=False,
    )

    # Product reference (from DynamoDB, not FK)
    product_id = Column(String(100), nullable=False)
    product_name = Column(String(255), nullable=False)

    # Quantity and pricing
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(10, 2), nullable=False)
    total_price = Column(Numeric(10, 2), nullable=False)

    # Relationship
    order = relationship("Order", back_populates="items")

    # Index
    __table_args__ = (Index("idx_order_item_order", "order_id"),)


class Payment(Base):
    """
    Payment model

    Payment information for an order.
    Audit trail of payment attempts.
    """

    __tablename__ = "payments"

    # Primary key
    payment_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        nullable=False,
    )

    # Tenant isolation
    tenant_id = Column(String(50), nullable=False, index=True)

    # Foreign key
    order_id = Column(
        UUID(as_uuid=True),
        ForeignKey("orders.order_id", ondelete="CASCADE"),
        nullable=False,
    )

    # Payment details
    amount = Column(Numeric(10, 2), nullable=False)
    status = Column(Enum(PaymentStatus), default=PaymentStatus.PENDING, nullable=False)
    method = Column(String(50), nullable=False)  # CARD, PAYPAL, INVOICE
    transaction_id = Column(String(255))
    error_message = Column(Text)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationship
    order = relationship("Order", back_populates="payment")

    # Indexes
    __table_args__ = (
        Index("idx_payment_tenant_status", "tenant_id", "status"),
        Index("idx_payment_order", "order_id"),
    )


class Invoice(Base):
    """
    Invoice model

    Invoice for a completed order.
    Used for accounting and reporting.
    """

    __tablename__ = "invoices"

    # Primary key
    invoice_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        nullable=False,
    )

    # Tenant isolation
    tenant_id = Column(String(50), nullable=False, index=True)

    # Foreign key
    order_id = Column(
        UUID(as_uuid=True),
        ForeignKey("orders.order_id", ondelete="CASCADE"),
        nullable=False,
    )

    # Invoice details
    invoice_number = Column(String(50), nullable=False, index=True)
    issued_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    due_date = Column(DateTime)
    paid_date = Column(DateTime)
    notes = Column(Text)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationship
    order = relationship("Order", back_populates="invoice")

    # Index
    __table_args__ = (
        Index("idx_invoice_tenant", "tenant_id"),
        Index("idx_invoice_number", "invoice_number"),
    )


class AuditLog(Base):
    """
    Audit Log model

    Immutable log of all user actions.
    Used for compliance, security, and debugging.

    Captures:
    - WHO made the change (user_id)
    - WHAT changed (resource_type, resource_id)
    - WHEN (created_at)
    - HOW (action, changes)
    """

    __tablename__ = "audit_logs"

    # Primary key
    log_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        nullable=False,
    )

    # Tenant isolation
    tenant_id = Column(String(50), nullable=False, index=True)

    # User context
    user_id = Column(String(100), nullable=False)
    user_email = Column(String(255))

    # Action details
    action = Column(String(100), nullable=False)  # CREATE, UPDATE, DELETE
    resource_type = Column(String(50), nullable=False)  # ORDER, PRODUCT, CUSTOMER
    resource_id = Column(String(100))

    # Changes (JSON for flexibility)
    changes = Column(JSON)  # {"field": {"old": "value", "new": "value"}}

    # Request context
    ip_address = Column(String(45))  # IPv4 or IPv6
    user_agent = Column(String(500))

    # Timestamp (immutable)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Indexes for querying
    __table_args__ = (
        Index("idx_audit_tenant_date", "tenant_id", "created_at"),
        Index("idx_audit_resource", "tenant_id", "resource_type", "resource_id"),
        Index("idx_audit_user", "tenant_id", "user_id"),
    )
