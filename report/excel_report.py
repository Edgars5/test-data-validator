from datetime import datetime
from collections import Counter

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.label import DataLabelList

def safe_append(ws, row):
    """Appends a row; any text starting with '=' is stored as text, never as a formula."""
    ws.append(row)
    for cell in ws[ws.max_row]:
        if isinstance(cell.value, str) and cell.value.startswith("="):
            cell.data_type = "s"






CATEGORIES = ["structural", "completeness", "uniqueness", "format", "range", "precision"]
def add_chart_sheet(wb, errors):
    """Creates the 'Chart' sheet: a small data table plus a bar chart of errors per category."""
    ws = wb.create_sheet("Chart")
    safe_append(ws, ["Category", "Errors"])
    for cell in ws[1]:
        cell.font = Font(bold=True)

    counts = Counter(e["category"] for e in errors)
    names = CATEGORIES + [c for c in counts if c not in CATEGORIES]   # unexpected categories too
    for name in names:
        safe_append(ws, [name, counts.get(name, 0)])
    last = ws.max_row
    ws.column_dimensions["A"].width = 18


    chart = BarChart()

    chart.type = "col"
    chart.gapWidth = 80  # space between bars in %, smaller = thicker bars (default 150)
    chart.width, chart.height = 22, 11  # in cm

    top = max([counts.get(n, 0) for n in names] + [0])
    axis_max = max(5, int(top * 1.2) + 1)  # headroom, so labels above the bars fit
    chart.title = "Errors by category"

    # Title and axis titles
    chart.title = "Errors by category"
    chart.title.overlay = False
    chart.x_axis.title = "Category"
    chart.x_axis.title.overlay = False
    chart.y_axis.title = "Number of errors"
    chart.y_axis.title.overlay = False

    # Axes
    chart.x_axis.delete = False
    chart.y_axis.delete = False
    chart.x_axis.tickLblPos = "low"  # category names at the bottom
    chart.y_axis.scaling.min = 0
    chart.y_axis.scaling.max = axis_max
    chart.y_axis.number_format = "0"  # whole numbers only
    chart.y_axis.majorUnit = 1 if axis_max <= 10 else None

    # Value labels
    chart.dataLabels = DataLabelList()
    chart.dataLabels.showVal = True
    chart.dataLabels.showSerName = False
    chart.dataLabels.showCatName = False
    chart.dataLabels.showLegendKey = False
    chart.dataLabels.showPercent = False
    chart.dataLabels.position = "outEnd"  # outside the bar, end side


    data = Reference(ws, min_col=2, min_row=1, max_row=last)
    cats = Reference(ws, min_col=1, min_row=2, max_row=last)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)

    chart.width, chart.height = 24, 12  # cm; wider so six category names don't collide
    ws.add_chart(chart, "D2")

    if not errors:
        ws["A12"] = "No errors found"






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

    add_chart_sheet(wb, errors)

    wb.save(out_path)