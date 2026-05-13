"""SQLAlchemy schema metadata used by Alembic migrations."""

from __future__ import annotations

from sqlalchemy import BigInteger, DateTime, Float, Index, MetaData, String, Table, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.sql import func


metadata = MetaData()


class Base(DeclarativeBase):
    metadata = metadata


class ScanHistory(Base):
    __tablename__ = "scan_history"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    created_at: Mapped[object] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    user_id: Mapped[str | None] = mapped_column(Text)
    filename: Mapped[str | None] = mapped_column(Text)
    sha256: Mapped[str | None] = mapped_column(Text)
    file_size_bytes: Mapped[int | None] = mapped_column(BigInteger)
    classification: Mapped[str | None] = mapped_column(Text)
    confidence: Mapped[float | None] = mapped_column(Float)
    obfuscation_risk_level: Mapped[str | None] = mapped_column(Text)
    overall_entropy: Mapped[float | None] = mapped_column(Float)
    model_path: Mapped[str | None] = mapped_column(Text)
    simple_report_path: Mapped[str | None] = mapped_column(Text)
    robust_report_path: Mapped[str | None] = mapped_column(Text)
    image_data_url: Mapped[str | None] = mapped_column(Text)
    image_width: Mapped[int | None] = mapped_column(BigInteger)
    image_height: Mapped[int | None] = mapped_column(BigInteger)

    __table_args__ = (Index("scan_history_user_created_idx", "user_id", "created_at"),)


scan_history_table: Table = ScanHistory.__table__
