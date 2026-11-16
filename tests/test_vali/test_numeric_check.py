import pandas as pd
from validators.numeric_check import check_numeric

CFG = {"age": {"type": "integer", "min": 0, "max": 120}}


def test_flags_below_min_and_above_max():
    df = pd.DataFrame({"age": ["25", "-1", "150", "120", "0"]})
    errors = check_numeric(df, CFG)
    assert [e["row"] for e in errors] == [3, 4]      # 0 and 120 are allowed


def test_ignores_empty_and_non_numeric():
    df = pd.DataFrame({"age": ["", "abc", "30"]})
    assert check_numeric(df, CFG) == []


def test_precision_uses_original_text():
    cfg = {"price": {"type": "float", "precision": 2}}
    df = pd.DataFrame({"price": ["1.5", "1.25", "1.255", "2"]})
    errors = check_numeric(df, cfg)
    assert [e["row"] for e in errors] == [4]


def test_no_rules_no_checks():
    df = pd.DataFrame({"age": ["999"]})
    assert check_numeric(df, {"age": {"type": "integer"}}) == []

def test_decimal_comma_precision_and_min():
    cfg = {"price": {"type": "float", "min": 1, "precision": 2}}
    df = pd.DataFrame({"price": ["1,5", "1,25", "1,255", "0,5"]})
    errors = check_numeric(df, cfg, decimal_separator=",")
    assert sorted(e["row"] for e in errors) == [4, 5]