import pandas as pd
from validators.type_check import check_types, is_float


def test_integer_column_flags_text_and_decimals():
    df = pd.DataFrame({"age": ["25", "abc", "3.5", ""]})
    errors = check_types(df, {"age": {"type": "integer"}})
    assert [e["row"] for e in errors] == [3, 4]      # empty row 5 ignored


def test_float_accepts_integers_and_decimals():
    assert is_float("3.14") and is_float("7") and is_float("-0.5")
    assert not is_float("nan") and not is_float("1e5") and not is_float("3,5")


def test_date_uses_configured_format():
    df = pd.DataFrame({"d": ["31.12.2025", "2025-12-31"]})
    errors = check_types(df, {"d": {"type": "date", "format": "%d.%m.%Y"}})
    assert [e["row"] for e in errors] == [3]


def test_string_and_missing_type_are_skipped():
    df = pd.DataFrame({"a": ["x"], "b": ["y"]})
    assert check_types(df, {"a": {"type": "string"}, "b": {}}) == []

def test_decimal_comma():
    assert is_float("3,5", ",") and is_float("-0,25", ",") and is_float("7", ",")
    assert not is_float("3.5", ",") and not is_float("3,5,1", ",")
    df = pd.DataFrame({"p": ["1,5", "1.5"]})
    errors = check_types(df, {"p": {"type": "float"}}, decimal_separator=",")
    assert [e["row"] for e in errors] == [3]


from validators.type_check import is_boolean, is_datetime

def test_boolean_and_datetime():
    assert is_boolean("TRUE") and is_boolean("no") and is_boolean("1") and not is_boolean("maybe")
    assert is_datetime("2025-12-31 14:30:00") and is_datetime("2025-12-31")
    assert not is_datetime("31.12.2025 14:30")
    assert is_datetime("31.12.2025 14:30", "%d.%m.%Y %H:%M")
    df = pd.DataFrame({"b": ["yes", "x", ""]})
    errors = check_types(df, {"b": {"type": "boolean"}})
    assert [e["row"] for e in errors] == [3]