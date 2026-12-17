"""add education fee transaction type and institutes

Revision ID: da63a8b90f42
Revises: 4b7e6a91c2d0
Create Date: 2026-12-16
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "da63a8b90f42"
down_revision: Union[str, Sequence[str], None] = "4b7e6a91c2d0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "password_reset",
        sa.Column("device_name", sa.String(), nullable=True)
    )

    op.add_column(
        "password_reset",
        sa.Column("device_type", sa.String(), nullable=True)
    )

    op.add_column(
        "password_reset",
        sa.Column("platform", sa.String(), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("password_reset", "platform")
    op.drop_column("password_reset", "device_type")
    op.drop_column("password_reset", "device_name")
