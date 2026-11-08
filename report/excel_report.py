from datetime import datetime
from collections import Counter
from openpyxl import Workbook
from openpyxl.styles import Font


def write_report(errors, warnings, file_name, total_rows, out_path):
    wb = Workbook()

    ws = wb.active
    ws.title = "Summary"
    ws.append(["File", file_name])
    ws.append(["Checked at", datetime.now().strftime("%Y-%m-%d %H:%M:%S")])
    ws.append(["Rows checked", total_rows])
    ws.append(["Total errors", len(errors)])
    ws.append([])
    ws.append(["Category", "Errors", "Share %"])
    for cell in ws[ws.max_row]:
        cell.font = Font(bold=True)
    counts = Counter(e["category"] for e in errors)
    for cat, n in counts.items():
        ws.append([cat, n, round(100 * n / len(errors), 1)])
    if not errors:
        ws.append(["No errors found", 0, 0])
    for w in warnings:
        ws.append(["Warning", w])
    ws.column_dimensions["A"].width = 28

    ws2 = wb.create_sheet("Errors")
    ws2.append(["No.", "Message", "Row", "Column", "Category", "Value"])
    for cell in ws2[1]:
        cell.font = Font(bold=True)
    for e in errors:
        ws2.append([e["no"], e["message"], e["row"], e["column"],
                    e["category"], e["value"]])
    ws2.freeze_panes = "A2"
    for col, width in zip("ABCDEF", (6, 75, 8, 18, 16, 22)):
        ws2.column_dimensions[col].width = width

    wb.save(out_path)