from __future__ import annotations

from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from excel_to_postgres.models import ImportBatch, OrderItem, ParentOrder, RawExcelRow
from excel_to_postgres.parser import parse_workbook


class DuplicateImportError(RuntimeError):
    pass


def init_db(engine) -> None:
    from excel_to_postgres.db import Base

    Base.metadata.create_all(bind=engine)


def import_excel(session: Session, file_path: str | Path, allow_duplicate: bool = False) -> ImportBatch:
    parsed = parse_workbook(file_path)
    existing = session.scalar(
        select(ImportBatch).where(ImportBatch.source_file_hash == parsed.file_hash)
    )
    if existing and not allow_duplicate:
        raise DuplicateImportError(
            f"File '{parsed.file_name}' is already imported in batch #{existing.id}."
        )

    batch = ImportBatch(
        source_file_name=parsed.file_name,
        source_file_hash=parsed.file_hash,
        sheet_name=parsed.sheet_name,
        total_rows_seen=parsed.total_rows_seen,
    )
    session.add(batch)
    session.flush()

    for raw_row in parsed.raw_rows:
        session.add(
            RawExcelRow(
                import_batch_id=batch.id,
                excel_row_number=raw_row["excel_row_number"],
                payload=raw_row["payload"],
                row_type=raw_row["row_type"],
            )
        )

    for parsed_parent in parsed.parent_orders:
        parent = ParentOrder(
            import_batch_id=batch.id,
            excel_row_number=parsed_parent.excel_row_number,
            parent_nomenclature=parsed_parent.parent_nomenclature,
            parent_characteristic=parsed_parent.parent_characteristic,
            color=parsed_parent.color,
            order_comment=parsed_parent.order_comment,
            in_work_qty=parsed_parent.in_work_qty,
            waiting_qty=parsed_parent.waiting_qty,
            extracted_order_code=parsed_parent.extracted_order_code,
            extracted_production_task_code=parsed_parent.extracted_production_task_code,
        )
        session.add(parent)
        session.flush()

        for parsed_item in parsed_parent.items:
            session.add(
                OrderItem(
                    parent_order_id=parent.id,
                    excel_row_number=parsed_item.excel_row_number,
                    nomenclature=parsed_item.nomenclature,
                    characteristic=parsed_item.characteristic,
                    quantity=parsed_item.quantity,
                )
            )

    session.commit()
    session.refresh(batch)
    return batch
