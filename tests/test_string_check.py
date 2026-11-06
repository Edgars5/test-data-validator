import pandas as pd
import pytest

import validators.string_check as sc
from validators.string_check import check_strings, compile_pattern

CFG = {"id": {"regex": "^CL[0-9]{4}$"}}


def test_flags_values_not_matching_pattern():
    df = pd.DataFrame({"id": ["CL0001", "CLX007", "CL12345", " CL0002"]})
    errors = check_strings(df, CFG)
    assert [e["row"] for e in errors] == [3, 4, 5]


def test_requires_full_match():
    df = pd.DataFrame({"id": ["CL0001xyz"]})
    assert len(check_strings(df, {"id": {"regex": "CL[0-9]{4}"}})) == 1


def test_empty_values_ignored():
    df = pd.DataFrame({"id": ["", "  ", "CL0001"]})
    assert check_strings(df, CFG) == []


def test_invalid_and_too_long_patterns_rejected():
    with pytest.raises(ValueError):
        compile_pattern("([a-z")
    with pytest.raises(ValueError):
        compile_pattern("a" * 500)


def test_timeout_is_handled(monkeypatch):
    class SlowPattern:
        def fullmatch(self, value, timeout=None):
            raise TimeoutError

    monkeypatch.setattr(sc, "compile_pattern", lambda p: SlowPattern())
    df = pd.DataFrame({"x": ["abc", "def"]})
    errors = check_strings(df, {"x": {"regex": "anything"}})
    assert len(errors) == 1                       # pēc pirmā taimauta kolonna tiek pārtraukta
    assert "pārtraukta" in errors[0]["description"]