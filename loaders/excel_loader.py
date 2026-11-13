from datetime import datetime, date, time

import pandas as pd
from openpyxl import load_workbook

from loaders.csv_loader import trim_trailing_empty
from loaders.header_detector import detect_header_row


def cell_to_text(value, decimal_separator="."):
    """Converts an Excel cell value to text (the validators work on strings)."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, datetime):
        if value.time() == time(0):
            return value.strftime("%Y-%m-%d")
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if value.is_integer():
            return str(int(value))
        return repr(value).replace(".", decimal_separator)
    return str(value)


def load_excel(path, sheet=None, header_row=None, decimal_separator="."):
    """Loads one Excel sheet as strings. Returns (DataFrame, header_row)."""
    try:
        wb = load_workbook(path, data_only=True)
    except Exception as e:                     # bojāts vai nepareizs fails
        raise ValueError(f"UMP03: File cannot be read: {e}")
    try:
        if sheet is not None and sheet not in wb.sheetnames:
            raise ValueError(f"UMP03: Sheet '{sheet}' not found. "
                             f"Available sheets: {', '.join(wb.sheetnames)}")
        ws = wb[sheet] if sheet is not None else wb.worksheets[0]
        rows = [list(r) for r in ws.iter_rows(min_row=1, min_col=1, values_only=True)]
    finally:
        wb.close()

    if header_row is None:
        header_row = detect_header_row(rows)
        if header_row is None:
            raise ValueError("UMP03: Header row could not be detected reliably. "
                             "Set 'header_row' (row number) in the file section of the config.")
    if header_row > len(rows):
        raise ValueError(f"UMP03: Header row {header_row} is beyond the end of the sheet")

    raw_header = rows[header_row - 1]
    names = [cell_to_text(c).strip() for c in raw_header]
    keep = [i for i, n in enumerate(names) if n != ""]
    kept_names = [names[i] for i in keep]
    dupes = sorted({n for n in kept_names if kept_names.count(n) > 1})
    if dupes:
        raise ValueError(f"UMP03: Duplicate column names in header: {', '.join(dupes)}")

    data = [[cell_to_text(r[i], decimal_separator) if i < len(r) else "" for i in keep]
            for r in rows[header_row:]]
    if not data:
        return pd.DataFrame(columns=kept_names, dtype=str), header_row
    df = pd.DataFrame(data, columns=kept_names, dtype=str)
    return trim_trailing_empty(df), header_row