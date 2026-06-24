"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-06-23

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

order_status = sa.Enum("new", "matching", "accepted", "in_progress", "done", "cancelled", name="order_status")
offer_response = sa.Enum("pending", "accepted", "declined", "expired", name="offer_response")
transaction_type = sa.Enum("payment", "commission", "payout", "refund", name="transaction_type")
payment_provider = sa.Enum("payme", "click", name="payment_provider")


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("tg_id", sa.BigInteger, nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("phone", sa.String(32), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_users_tg_id", "users", ["tg_id"], unique=True)

    op.create_table(
        "executors",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("tg_id", sa.BigInteger, nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("phone", sa.String(32), nullable=True),
        sa.Column("photo_file_id", sa.String(255), nullable=True),
        sa.Column("rating", sa.Numeric(3, 2), nullable=False, server_default="5.0"),
        sa.Column("is_verified", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("balance", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_executors_tg_id", "executors", ["tg_id"], unique=True)

    op.create_table(
        "orders",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("client_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("executor_id", sa.Integer, sa.ForeignKey("executors.id"), nullable=True),
        sa.Column("from_address", sa.String(500), nullable=False),
        sa.Column("to_address", sa.String(500), nullable=False),
        sa.Column("from_lat", sa.Numeric(10, 6), nullable=True),
        sa.Column("from_lon", sa.Numeric(10, 6), nullable=True),
        sa.Column("to_lat", sa.Numeric(10, 6), nullable=True),
        sa.Column("to_lon", sa.Numeric(10, 6), nullable=True),
        sa.Column("workers_count", sa.Integer, nullable=False),
        sa.Column("hours", sa.Numeric(4, 1), nullable=False),
        sa.Column("floor", sa.Integer, nullable=False, server_default="1"),
        sa.Column("has_elevator", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("comment", sa.Text, nullable=True),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", order_status, nullable=False, server_default="new"),
        sa.Column("price", sa.Numeric(12, 2), nullable=False),
        sa.Column("commission", sa.Numeric(12, 2), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "order_offers",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("order_id", sa.Integer, sa.ForeignKey("orders.id"), nullable=False),
        sa.Column("executor_id", sa.Integer, sa.ForeignKey("executors.id"), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("response", offer_response, nullable=False, server_default="pending"),
        sa.Column("responded_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "transactions",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("executor_id", sa.Integer, sa.ForeignKey("executors.id"), nullable=True),
        sa.Column("order_id", sa.Integer, sa.ForeignKey("orders.id"), nullable=True),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("type", transaction_type, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "gateway_payments",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("order_id", sa.Integer, sa.ForeignKey("orders.id"), nullable=False),
        sa.Column("provider", payment_provider, nullable=False),
        sa.Column("provider_transaction_id", sa.String(64), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("state", sa.Integer, nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("performed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_gateway_payments_provider_tx_id", "gateway_payments", ["provider_transaction_id"], unique=True)


def downgrade() -> None:
    op.drop_table("gateway_payments")
    op.drop_table("transactions")
    op.drop_table("order_offers")
    op.drop_table("orders")
    op.drop_index("ix_executors_tg_id", table_name="executors")
    op.drop_table("executors")
    op.drop_index("ix_users_tg_id", table_name="users")
    op.drop_table("users")
    order_status.drop(op.get_bind(), checkfirst=True)
    offer_response.drop(op.get_bind(), checkfirst=True)
    transaction_type.drop(op.get_bind(), checkfirst=True)
    payment_provider.drop(op.get_bind(), checkfirst=True)
