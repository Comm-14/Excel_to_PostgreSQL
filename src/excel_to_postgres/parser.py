from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path

from openpyxl import load_workbook


PARSER_VERSION = "1"
HEADER_ROW = 6
ORDER_CODE_RE = re.compile(r"\b[А-ЯA-Z]{2,4}-\d{6,}\b")
PRODUCTION_TASK_RE = re.compile(
    r"Номер задания на производство:\s*([А-ЯA-Z]{2,4}-\d{4,})",
    re.IGNORECASE,
)


@dataclass
class ParsedItem:
    excel_row_number: int
    nomenclature: str
    characteristic: str
    quantity: int | None


@dataclass
class ParsedParentOrder:
    excel_row_number: int
    parent_nomenclature: str
    parent_characteristic: str
    color: str | None
    order_comment: str | None
    in_work_qty: int | None
    waiting_qty: int | None
    extracted_order_code: str | None
    extracted_production_task_code: str | None
    items: list[ParsedItem] = field(default_factory=list)


@dataclass
class ParsedWorkbook:
    file_name: str
    file_hash: str
    sheet_name: str
    total_rows_seen: int
    raw_rows: list[dict]
    parent_orders: list[ParsedParentOrder]


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def normalize_text(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def normalize_int(value: object) -> int | None:
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return int(value)
    text = str(value).strip().replace(",", ".")
    if not text:
        return None
    return int(float(text))


def parse_comment_metadata(comment: str | None) -> tuple[str | None, str | None]:
    if not comment:
        return None, None
    order_code_match = ORDER_CODE_RE.search(comment)
    task_match = PRODUCTION_TASK_RE.search(comment)
    return (
        order_code_match.group(0) if order_code_match else None,
        task_match.group(1) if task_match else None,
    )


def is_parent_row(cells: dict[str, object]) -> bool:
    return any(
        normalize_text(cells.get(column)) is not None for column in ("F", "G", "H", "I")
    )


def is_child_row(cells: dict[str, object]) -> bool:
    return normalize_text(cells.get("A")) is not None and normalize_text(cells.get("D")) is not None


def parse_workbook(path: str | Path) -> ParsedWorkbook:
    workbook_path = Path(path)
    workbook = load_workbook(workbook_path, data_only=True, read_only=True)
    worksheet = workbook[workbook.sheetnames[0]]

    raw_rows: list[dict] = []
    parent_orders: list[ParsedParentOrder] = []
    current_parent: ParsedParentOrder | None = None

    for row_number, row in enumerate(
        worksheet.iter_rows(min_row=HEADER_ROW + 1, max_col=10, values_only=True),
        start=HEADER_ROW + 1,
    ):
        cells = {
            "A": row[0],
            "D": row[3],
            "F": row[5],
            "G": row[6],
            "H": row[7],
            "I": row[8],
            "J": row[9],
        }
        normalized_payload = {
            key: normalize_text(value) if key != "J" else normalize_int(value)
            for key, value in cells.items()
        }
        if not any(value is not None for value in normalized_payload.values()):
            continue

        if is_parent_row(cells):
            order_comment = normalize_text(cells.get("G"))
            extracted_order_code, extracted_task_code = parse_comment_metadata(order_comment)
            current_parent = ParsedParentOrder(
                excel_row_number=row_number,
                parent_nomenclature=normalize_text(cells.get("A")) or "",
                parent_characteristic=normalize_text(cells.get("D")) or "",
                color=normalize_text(cells.get("F")),
                order_comment=order_comment,
                in_work_qty=normalize_int(cells.get("H")),
                waiting_qty=normalize_int(cells.get("I")),
                extracted_order_code=extracted_order_code,
                extracted_production_task_code=extracted_task_code,
            )
            parent_orders.append(current_parent)
            row_type = "parent"
        elif is_child_row(cells):
            row_type = "child"
            if current_parent is not None:
                current_parent.items.append(
                    ParsedItem(
                        excel_row_number=row_number,
                        nomenclature=normalize_text(cells.get("A")) or "",
                        characteristic=normalize_text(cells.get("D")) or "",
                        quantity=normalize_int(cells.get("J")),
                    )
                )
        else:
            row_type = "unknown"

        raw_rows.append(
            {
                "excel_row_number": row_number,
                "row_type": row_type,
                "payload": normalized_payload,
            }
        )

    workbook.close()
    return ParsedWorkbook(
        file_name=workbook_path.name,
        file_hash=file_sha256(workbook_path),
        sheet_name=worksheet.title,
        total_rows_seen=len(raw_rows),
        raw_rows=raw_rows,
        parent_orders=parent_orders,
    )
