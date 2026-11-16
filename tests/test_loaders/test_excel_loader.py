from datetime import datetime

import pytest
from openpyxl import Workbook

from loaders.excel_loader import load_excel
from validators.null_check import check_nulls


def make_xlsx(path, rows, sheet="Data"):
    wb = Workbook()
    ws = wb.active
    ws.title = sheet
    for r, row in enumerate(rows, start=1):
        for c, value in enumerate(row, start=1):
            if value is not None:
                ws.cell(row=r, column=c, value=value)
    wb.save(path)


def test_auto_header_and_real_row_numbers(tmp_path):
    f = tmp_path / "a.xlsx"
    make_xlsx(f, [["Report title"], [], ["ID", "Age"], ["A", 1], ["B", None]])
    df, header_row = load_excel(f)
    assert header_row == 3
    assert list(df.columns) == ["ID", "Age"]
    errors = check_nulls(df, {"Age": {"nullable": False}}, header_row)
    assert [e["row"] for e in errors] == [5]          # rinda 5 Excelī


def test_values_become_text(tmp_path):
    f = tmp_path / "b.xlsx"
    make_xlsx(f, [["n", "p", "d"], [25.0, 1.5, datetime(2025, 12, 31)]])
    df, _ = load_excel(f, decimal_separator=",")
    assert list(df.iloc[0]) == ["25", "1,5", "2025-12-31"]


def test_sheet_selection(tmp_path):
    f = tmp_path / "c.xlsx"
    make_xlsx(f, [["x", "y"], ["1", "2"]], sheet="Other")
    assert load_excel(f, sheet="Other")[0].shape == (1, 2)
    with pytest.raises(ValueError, match="UMP03"):
        load_excel(f, sheet="Missing")


def test_manual_header_row_and_undetectable(tmp_path):
    f = tmp_path / "d.xlsx"
    make_xlsx(f, [["only title"], ["x"]])
    with pytest.raises(ValueError, match="header_row"):
        load_excel(f)
    df, h = load_excel(f, header_row=1)
    assert h == 1 and list(df.columns) == ["only title"]


def test_duplicate_header_and_broken_file(tmp_path):
    f = tmp_path / "e.xlsx"
    make_xlsx(f, [["a", "a"], ["1", "2"]])
    with pytest.raises(ValueError, match="Duplicate"):
        load_excel(f)
    bad = tmp_path / "bad.xlsx"
    bad.write_text("not an excel file")
    with pytest.raises(ValueError, match="UMP03"):
        load_excel(bad)