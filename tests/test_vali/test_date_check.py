from datetime import date

import pandas as pd
import pytest

from validators.date_check import check_dates, resolve_limit

CFG = {"d": {"type": "date", "min_date": "2000-01-01", "max_date": "2025-12-31"}}


def test_flags_before_min_and_after_max():
    df = pd.DataFrame({"d": ["2010-06-01", "1999-12-31", "2026-01-01", "2000-01-01", "2025-12-31"]})
    errors = check_dates(df, CFG)
    assert [e["row"] for e in errors] == [3, 4]      # robežas ir atļautas


def test_wrong_format_and_empty_are_ignored_here():
    df = pd.DataFrame({"d": ["", "31.12.2010", "abc"]})
    assert check_dates(df, CFG) == []                # formātu atzīmē type_check


def test_today_is_resolved_with_fixed_date():
    cfg = {"d": {"type": "date", "max_date": "today"}}
    df = pd.DataFrame({"d": ["2024-06-01", "2024-06-02"]})
    errors = check_dates(df, cfg, today=date(2024, 6, 1))
    assert [e["row"] for e in errors] == [3]


def test_yaml_date_object_and_custom_format():
    assert resolve_limit(date(2020, 1, 1), "%Y-%m-%d") == date(2020, 1, 1)
    cfg = {"d": {"type": "date", "format": "%d.%m.%Y", "min_date": "01.01.2000"}}
    df = pd.DataFrame({"d": ["31.12.1999", "01.01.2000"]})
    assert [e["row"] for e in check_dates(df, cfg)] == [2]


def test_invalid_limit_rejected():
    with pytest.raises(ValueError):
        resolve_limit("not a date", "%Y-%m-%d")