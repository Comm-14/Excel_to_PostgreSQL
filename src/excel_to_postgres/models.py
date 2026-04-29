from __future__ import annotations

from typing import Optional

from sqlalchemy import ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from excel_to_postgres.db import Base


class ImportBatch(Base):
    __tablename__ = "import_batches"

    id: Mapped[int] = mapped_column(primary_key=True)
    source_file_name: Mapped[str] = mapped_column(String(255))
    source_file_hash: Mapped[str] = mapped_column(String(64), unique=True)
    sheet_name: Mapped[str] = mapped_column(String(255))
    total_rows_seen: Mapped[int] = mapped_column(Integer)
    parser_version: Mapped[str] = mapped_column(String(32), default="1")

    raw_rows: Mapped[list["RawExcelRow"]] = relationship(back_populates="import_batch", cascade="all, delete-orphan")
    parent_orders: Mapped[list["ParentOrder"]] = relationship(back_populates="import_batch", cascade="all, delete-orphan")


class RawExcelRow(Base):
    __tablename__ = "raw_excel_rows"
    __table_args__ = (
        UniqueConstraint("import_batch_id", "excel_row_number", name="uq_raw_excel_row_batch_row"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    import_batch_id: Mapped[int] = mapped_column(ForeignKey("import_batches.id", ondelete="CASCADE"))
    excel_row_number: Mapped[int] = mapped_column(Integer)
    payload: Mapped[dict] = mapped_column(JSON)
    row_type: Mapped[str] = mapped_column(String(32))

    import_batch: Mapped["ImportBatch"] = relationship(back_populates="raw_rows")


class ParentOrder(Base):
    __tablename__ = "parent_orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    import_batch_id: Mapped[int] = mapped_column(ForeignKey("import_batches.id", ondelete="CASCADE"))
    excel_row_number: Mapped[int] = mapped_column(Integer)
    parent_nomenclature: Mapped[str] = mapped_column(Text)
    parent_characteristic: Mapped[str] = mapped_column(Text)
    color: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    order_comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    in_work_qty: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    waiting_qty: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    extracted_order_code: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    extracted_production_task_code: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)

    import_batch: Mapped["ImportBatch"] = relationship(back_populates="parent_orders")
    items: Mapped[list["OrderItem"]] = relationship(back_populates="parent_order", cascade="all, delete-orphan")


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    parent_order_id: Mapped[int] = mapped_column(ForeignKey("parent_orders.id", ondelete="CASCADE"))
    excel_row_number: Mapped[int] = mapped_column(Integer)
    nomenclature: Mapped[str] = mapped_column(Text)
    characteristic: Mapped[str] = mapped_column(Text)
    quantity: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    parent_order: Mapped["ParentOrder"] = relationship(back_populates="items")
