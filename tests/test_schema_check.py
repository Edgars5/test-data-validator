from validators.schema_check import check_schema
import pandas as pd

CFG = {"id": {"required": True}, "age": {"required": True}, "note": {"required": False}}


def test_missing_required_column_is_structural_error():
    df = pd.DataFrame(columns=["id", "note"])
    errors, warnings = check_schema(df, CFG)
    assert len(errors) == 1
    assert errors[0]["column"] == "age"
    assert errors[0]["category"] == "structural"
    assert errors[0]["row"] is None


def test_missing_optional_column_is_only_a_warning():
    df = pd.DataFrame(columns=["id", "age"])
    errors, warnings = check_schema(df, CFG)
    assert errors == []
    assert any("note" in w and "not in the file" in w for w in warnings)


def test_extra_file_column_is_a_warning():
    df = pd.DataFrame(columns=["id", "age", "note", "city"])
    errors, warnings = check_schema(df, CFG)
    assert errors == []
    assert any("city" in w and "not in config" in w for w in warnings)


def test_perfect_match_gives_nothing():
    df = pd.DataFrame(columns=["id", "age", "note"])
    assert check_schema(df, CFG) == ([], [])