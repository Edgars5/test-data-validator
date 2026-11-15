from openpyxl import load_workbook
from report.excel_report import write_report

def err(no, row, column, category, value="x"):
    return {"no": no, "message": f"Kļūda {no}", "row": row, "column": column,
            "category": category, "value": value, "description": "d"}


def sheet_rows(ws):
    return [list(r) for r in ws.iter_rows(values_only=True)]


def test_workbook_has_three_sheets(tmp_path):
    out = tmp_path / "s.xlsx"
    write_report([], [], "f.csv", 1, out)
    assert load_workbook(out).sheetnames == ["Summary", "Errors", "Chart"]


def test_summary_counts_and_shares(tmp_path):
    errors = [err(1, 2, "id", "format"), err(2, 3, "id", "format"),
              err(3, 4, "id", "format"), err(4, 5, "age", "range")]
    out = tmp_path / "sum.xlsx"
    write_report(errors, ["some warning"], "data.csv", 10, out)
    rows = sheet_rows(load_workbook(out)["Summary"])
    assert ["File", "data.csv"] in [r[:2] for r in rows]
    assert ["Rows checked", 10] in [r[:2] for r in rows]
    assert ["Total errors", 4] in [r[:2] for r in rows]
    assert ["format", 3, 75.0] in [r[:3] for r in rows]
    assert ["range", 1, 25.0] in [r[:3] for r in rows]
    assert ["Warning", "some warning"] in [r[:2] for r in rows]


def test_summary_without_errors_says_so(tmp_path):
    out = tmp_path / "none.xlsx"
    write_report([], [], "f.csv", 5, out)
    rows = sheet_rows(load_workbook(out)["Summary"])
    assert ["No errors found", 0, 0] in [r[:3] for r in rows]


def test_errors_sheet_content_and_header_freeze(tmp_path):
    errors = [err(1, 2, "id", "completeness", ""), err(2, 7, "age", "range", "999")]
    out = tmp_path / "e.xlsx"
    write_report(errors, [], "f.csv", 6, out)
    ws = load_workbook(out)["Errors"]
    rows = sheet_rows(ws)
    assert rows[0] == ["No.", "Message", "Row", "Column", "Category", "Value"]
    assert rows[1][0] == 1 and rows[1][2:5] == [2, "id", "completeness"]
    assert rows[2][2:6] == [7, "age", "range", "999"]
    assert ws.freeze_panes == "A2"