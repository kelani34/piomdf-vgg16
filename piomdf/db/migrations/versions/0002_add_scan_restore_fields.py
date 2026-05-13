"""add scan restore fields

Revision ID: 0002_add_scan_restore_fields
Revises: 0001_create_scan_history
Create Date: 2026-05-12
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "0002_add_scan_restore_fields"
down_revision = "0001_create_scan_history"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("scan_history", sa.Column("image_data_url", sa.Text(), nullable=True))
    op.add_column("scan_history", sa.Column("image_width", sa.BigInteger(), nullable=True))
    op.add_column("scan_history", sa.Column("image_height", sa.BigInteger(), nullable=True))


def downgrade() -> None:
    op.drop_column("scan_history", "image_height")
    op.drop_column("scan_history", "image_width")
    op.drop_column("scan_history", "image_data_url")
