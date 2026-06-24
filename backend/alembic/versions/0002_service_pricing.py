"""service type + extras pricing fields

Revision ID: 0002_service_pricing
Revises: 0001_initial
Create Date: 2026-06-24

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_service_pricing"
down_revision: Union[str, None] = "0001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

service_type = sa.Enum("standard", "takelazh", "truck_unload", "evening", name="service_type")


def upgrade() -> None:
    service_type.create(op.get_bind(), checkfirst=True)
    op.add_column(
        "orders",
        sa.Column("service_type", service_type, nullable=False, server_default="standard"),
    )
    op.add_column("orders", sa.Column("extra_transport", sa.Boolean, nullable=False, server_default="false"))
    op.add_column("orders", sa.Column("extra_rohlya", sa.Boolean, nullable=False, server_default="false"))
    op.add_column("orders", sa.Column("extra_telezhka", sa.Boolean, nullable=False, server_default="false"))


def downgrade() -> None:
    op.drop_column("orders", "extra_telezhka")
    op.drop_column("orders", "extra_rohlya")
    op.drop_column("orders", "extra_transport")
    op.drop_column("orders", "service_type")
    service_type.drop(op.get_bind(), checkfirst=True)
