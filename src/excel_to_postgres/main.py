from __future__ import annotations

import argparse
from pathlib import Path

from sqlalchemy import func, select

from excel_to_postgres.db import SessionLocal, get_engine
from excel_to_postgres.models import ImportBatch, OrderItem, ParentOrder
from excel_to_postgres.service import DuplicateImportError, import_excel, init_db


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="excel-to-postgres",
        description="Import dispatcher Excel data into PostgreSQL.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("init-db", help="Create database tables.")

    import_parser = subparsers.add_parser("import", help="Import an Excel workbook.")
    import_parser.add_argument("file", help="Path to the xlsx file.")
    import_parser.add_argument(
        "--allow-duplicate",
        action="store_true",
        help="Allow importing the same file hash more than once.",
    )

    return parser


def command_init_db() -> None:
    init_db(get_engine())
    print("Database schema is ready.")


def command_import(file_path: str, allow_duplicate: bool) -> None:
    resolved_path = Path(file_path).expanduser().resolve()
    if not resolved_path.exists():
        raise FileNotFoundError(f"File not found: {resolved_path}")

    with SessionLocal() as session:
        batch = import_excel(session, resolved_path, allow_duplicate=allow_duplicate)

        parent_count = session.scalar(
            select(func.count()).select_from(ParentOrder).where(ParentOrder.import_batch_id == batch.id)
        )
        item_count = session.scalar(
            select(func.count())
            .select_from(OrderItem)
            .join(ParentOrder, ParentOrder.id == OrderItem.parent_order_id)
            .where(ParentOrder.import_batch_id == batch.id)
        )

    print(
        f"Imported batch #{batch.id}: {batch.source_file_name} | "
        f"sheet={batch.sheet_name} | raw_rows={batch.total_rows_seen} | "
        f"parent_orders={parent_count} | items={item_count}"
    )


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "init-db":
        command_init_db()
        return

    if args.command == "import":
        try:
            command_import(args.file, args.allow_duplicate)
        except DuplicateImportError as exc:
            raise SystemExit(str(exc)) from exc
        return

    raise SystemExit(f"Unknown command: {args.command}")


if __name__ == "__main__":
    main()
