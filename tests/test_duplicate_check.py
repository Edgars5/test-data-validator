import pandas as pd
from validators.duplicate_check import check_duplicates

CFG = {"id": {"unique": True}, "city": {"unique": False}}


def test_flags_all_duplicate_rows():
    df = pd.DataFrame({"id": ["A", "B", "A"], "city": ["x", "x", "x"]})
    errors = check_duplicates(df, CFG)
    assert sorted(e["row"] for e in errors) == [2, 4]


def test_empty_values_not_duplicates():
    df = pd.DataFrame({"id": ["", "", "A"], "city": ["x", "x", "x"]})
    assert check_duplicates(df, CFG) == []