"""Initial database schema

Creates all tables for multi-tenant order management:
- customers: Store customer information
- orders: Store order records
- order_items: Line items in orders
- payments: Payment records
- invoices: Invoice records
- audit_logs: Immutable audit trail

Revision ID: 001_initial_schema
Revises:
Create Date: 2026-08-05

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001_initial_schema'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create initial schema"""

    # Create customers table
    op.create_table(
        'customers',
        sa.Column('customer_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('tenant_id', sa.String(50), nullable=False),
        sa.Column('email', sa.String(255), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('phone', sa.String(20), nullable=True),
        sa.Column('address_line1', sa.String(255), nullable=True),
        sa.Column('address_line2', sa.String(255), nullable=True),
        sa.Column('city', sa.String(100), nullable=True),
        sa.Column('state', sa.String(50), nullable=True),
        sa.Column('postal_code', sa.String(20), nullable=True),
        sa.Column('country', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('customer_id'),
    )
    op.create_index('idx_customer_tenant_email', 'customers', ['tenant_id', 'email'])
    op.create_index('idx_customer_tenant', 'customers', ['tenant_id'])

    # Create orders table
    op.create_table(
        'orders',
        sa.Column('order_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('tenant_id', sa.String(50), nullable=False),
        sa.Column('customer_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('total_amount', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column('currency', sa.String(3), nullable=False),
        sa.Column('status', sa.Enum('PENDING', 'PROCESSING', 'SHIPPED', 'DELIVERED', 'CANCELLED', 'REFUNDED', name='orderstatus'), nullable=False),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['customer_id'], ['customers.customer_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('order_id'),
    )
    op.create_index('idx_order_tenant_status', 'orders', ['tenant_id', 'status'])
    op.create_index('idx_order_tenant_date', 'orders', ['tenant_id', 'created_at'])
    op.create_index('idx_order_customer', 'orders', ['customer_id'])

    # Create order_items table
    op.create_table(
        'order_items',
        sa.Column('order_item_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('order_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('product_id', sa.String(100), nullable=False),
        sa.Column('product_name', sa.String(255), nullable=False),
        sa.Column('quantity', sa.Integer(), nullable=False),
        sa.Column('unit_price', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column('total_price', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.ForeignKeyConstraint(['order_id'], ['orders.order_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('order_item_id'),
    )
    op.create_index('idx_order_item_order', 'order_items', ['order_id'])

    # Create payments table
    op.create_table(
        'payments',
        sa.Column('payment_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('tenant_id', sa.String(50), nullable=False),
        sa.Column('order_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('amount', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column('status', sa.Enum('PENDING', 'COMPLETED', 'FAILED', 'REFUNDED', name='paymentstatus'), nullable=False),
        sa.Column('method', sa.String(50), nullable=False),
        sa.Column('transaction_id', sa.String(255), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['order_id'], ['orders.order_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('payment_id'),
    )
    op.create_index('idx_payment_tenant_status', 'payments', ['tenant_id', 'status'])
    op.create_index('idx_payment_order', 'payments', ['order_id'])

    # Create invoices table
    op.create_table(
        'invoices',
        sa.Column('invoice_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('tenant_id', sa.String(50), nullable=False),
        sa.Column('order_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('invoice_number', sa.String(50), nullable=False),
        sa.Column('issued_date', sa.DateTime(), nullable=False),
        sa.Column('due_date', sa.DateTime(), nullable=True),
        sa.Column('paid_date', sa.DateTime(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['order_id'], ['orders.order_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('invoice_id'),
    )
    op.create_index('idx_invoice_tenant', 'invoices', ['tenant_id'])
    op.create_index('idx_invoice_number', 'invoices', ['invoice_number'])

    # Create audit_logs table
    op.create_table(
        'audit_logs',
        sa.Column('log_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('tenant_id', sa.String(50), nullable=False),
        sa.Column('user_id', sa.String(100), nullable=False),
        sa.Column('user_email', sa.String(255), nullable=True),
        sa.Column('action', sa.String(100), nullable=False),
        sa.Column('resource_type', sa.String(50), nullable=False),
        sa.Column('resource_id', sa.String(100), nullable=True),
        sa.Column('changes', sa.JSON(), nullable=True),
        sa.Column('ip_address', sa.String(45), nullable=True),
        sa.Column('user_agent', sa.String(500), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('log_id'),
    )
    op.create_index('idx_audit_tenant_date', 'audit_logs', ['tenant_id', 'created_at'])
    op.create_index('idx_audit_resource', 'audit_logs', ['tenant_id', 'resource_type', 'resource_id'])
    op.create_index('idx_audit_user', 'audit_logs', ['tenant_id', 'user_id'])


def downgrade() -> None:
    """Drop all tables"""

    op.drop_index('idx_audit_user', table_name='audit_logs')
    op.drop_index('idx_audit_resource', table_name='audit_logs')
    op.drop_index('idx_audit_tenant_date', table_name='audit_logs')
    op.drop_table('audit_logs')

    op.drop_index('idx_invoice_number', table_name='invoices')
    op.drop_index('idx_invoice_tenant', table_name='invoices')
    op.drop_table('invoices')

    op.drop_index('idx_payment_order', table_name='payments')
    op.drop_index('idx_payment_tenant_status', table_name='payments')
    op.drop_table('payments')

    op.drop_index('idx_order_item_order', table_name='order_items')
    op.drop_table('order_items')

    op.drop_index('idx_order_customer', table_name='orders')
    op.drop_index('idx_order_tenant_date', table_name='orders')
    op.drop_index('idx_order_tenant_status', table_name='orders')
    op.drop_table('orders')

    op.drop_index('idx_customer_tenant', table_name='customers')
    op.drop_index('idx_customer_tenant_email', table_name='customers')
    op.drop_table('customers')
