"""create scan history table

Revision ID: 0001_create_scan_history
Revises:
Create Date: 2026-05-12
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "0001_create_scan_history"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "scan_history",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("user_id", sa.Text(), nullable=True),
        sa.Column("filename", sa.Text(), nullable=True),
        sa.Column("sha256", sa.Text(), nullable=True),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=True),
        sa.Column("classification", sa.Text(), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("obfuscation_risk_level", sa.Text(), nullable=True),
        sa.Column("overall_entropy", sa.Float(), nullable=True),
        sa.Column("model_path", sa.Text(), nullable=True),
        sa.Column("simple_report_path", sa.Text(), nullable=True),
        sa.Column("robust_report_path", sa.Text(), nullable=True),
        sa.Column("image_data_url", sa.Text(), nullable=True),
        sa.Column("image_width", sa.BigInteger(), nullable=True),
        sa.Column("image_height", sa.BigInteger(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("scan_history_user_created_idx", "scan_history", ["user_id", "created_at"])


def downgrade() -> None:
    op.drop_index("scan_history_user_created_idx", table_name="scan_history")
    op.drop_table("scan_history")
