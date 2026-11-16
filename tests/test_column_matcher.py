import pandas as pd

from loaders.column_matcher import match_columns

CFG = {"client_id": {}, "age": {}}


def test_lenient_matches_case_and_spaces():
    df = pd.DataFrame(columns=["Client ID", " AGE  ", "city"])
    out, warnings = match_columns(df, CFG, "lenient")
    assert list(out.columns) == ["client_id", "age", "city"]
    assert len(warnings) == 2


def test_strict_changes_nothing():
    df = pd.DataFrame(columns=["Client ID", "age"])
    out, warnings = match_columns(df, CFG, "strict")
    assert list(out.columns) == ["Client ID", "age"] and warnings == []


def test_unmatched_and_ambiguous_columns_left_alone():
    df = pd.DataFrame(columns=["Client ID", "client id", "x"])
    out, warnings = match_columns(df, {"client_id": {}}, "lenient")
    assert list(out.columns) == ["Client ID", "client id", "x"]
    assert any("several" in w for w in warnings)