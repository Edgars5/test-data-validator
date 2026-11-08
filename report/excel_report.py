from datetime import datetime
from collections import Counter

from openpyxl import Workbook
from openpyxl.styles import Font


def safe_append(ws, row):
    """Appends a row; any text starting with '=' is stored as text, never as a formula."""
    ws.append(row)
    for cell in ws[ws.max_row]:
        if isinstance(cell.value, str) and cell.value.startswith("="):
            cell.data_type = "s"

def write_report(errors, warnings, file_name, total_rows, out_path):
    wb = Workbook()

    ws = wb.active

    ws.title = "Summary"

    safe_append(ws, ["File", file_name])
    safe_append(ws, ["Checked at", datetime.now().strftime("%Y-%m-%d %H:%M:%S")])
    safe_append(ws, ["Rows checked", total_rows])
    safe_append(ws, ["Total errors", len(errors)])
    ws.append([])
    safe_append(ws, ["Category", "Errors", "Share %"])

    for cell in ws[ws.max_row]:
        cell.font = Font(bold=True)

    counts = Counter(e["category"] for e in errors)

    for cat, n in counts.items():
        safe_append(ws, [cat, n, round(100 * n / len(errors), 1)])

    if not errors:
        safe_append(ws, ["No errors found", 0, 0])

    for w in warnings:
        safe_append(ws, ["Warning", w])

    ws.column_dimensions["A"].width = 28



    ws2 = wb.create_sheet("Errors")
    safe_append(ws2, ["No.", "Message", "Row", "Column", "Category", "Value"])

    for cell in ws2[1]:
        cell.font = Font(bold=True)

    for e in errors:
        safe_append(ws2, [e["no"], e["message"], e["row"], e["column"],
                    e["category"], e["value"]])

    ws2.freeze_panes = "A2"
    for col, width in zip("ABCDEF", (6, 75, 8, 18, 16, 22)):
        ws2.column_dimensions[col].width = width

    wb.save(out_path)