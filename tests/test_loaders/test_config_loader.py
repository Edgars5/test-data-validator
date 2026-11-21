import pytest

from loaders.config_loader import validate_config, load_config

GOOD = {
    "file": {"type": "csv", "delimiter": ",", "encoding": "utf-8", "match_mode": "lenient"},
    "columns": {
        "id": {"required": True, "nullable": False, "unique": True,
               "type": "string", "regex": "^CL[0-9]{4}$"},
        "age": {"type": "integer", "min": 0, "max": 120},
        "price": {"type": "float", "precision": 2},
        "born": {"type": "date", "format": "%Y-%m-%d",
                 "min_date": "1900-01-01", "max_date": "today"},
    },
}


def bad(column_rules):
    return validate_config({"columns": {"x": column_rules}})


def test_valid_config_has_no_problems():
    assert validate_config(GOOD) == []


def test_unknown_parameter_and_type():
    assert any("unknown parameter" in p for p in bad({"nulable": False}))
    assert any("unknown type" in p for p in bad({"type": "number"}))


def test_bool_parameters_must_be_booleans():
    assert any("true or false" in p for p in bad({"required": "yes please"}))


def test_numeric_rules_checked():
    assert any("greater than" in p for p in bad({"type": "integer", "min": 10, "max": 5}))
    assert any("requires type" in p for p in bad({"type": "string", "min": 1}))
    assert any("precision" in p for p in bad({"type": "float", "precision": -1}))


def test_invalid_and_misplaced_regex():
    assert bad({"type": "string", "regex": "([a-z"})
    assert any("requires type string" in p for p in bad({"type": "integer", "regex": "x"}))


def test_date_rules_checked():
    assert any("invalid date format" in p for p in bad({"type": "date", "format": "abc"}))
    assert any("not a valid date" in p for p in bad({"type": "date", "max_date": "tomorrowish"}))
    assert any("later than" in p for p in bad(
        {"type": "date", "min_date": "2030-01-01", "max_date": "2020-01-01"}))
    assert any("require type date" in p for p in bad({"type": "string", "min_date": "2020-01-01"}))


def test_missing_columns_section():
    assert validate_config({"file": {"type": "csv"}})
    assert validate_config(["not", "a", "mapping"])


def test_all_problems_are_collected():
    problems = validate_config({"columns": {"a": {"type": "xx"}, "b": {"oops": 1}}})
    assert len(problems) == 2


def test_load_config_errors(tmp_path):
    with pytest.raises(ValueError, match="UMP01"):
        load_config(tmp_path / "missing.yaml")
    broken = tmp_path / "broken.yaml"
    broken.write_text("columns: [unclosed", encoding="utf-8")
    with pytest.raises(ValueError, match="UMP02"):
        load_config(broken)


def test_load_config_ok(tmp_path):
    f = tmp_path / "ok.yaml"
    f.write_text("columns:\n  id:\n    required: true\n  note:\n", encoding="utf-8")
    cfg = load_config(f)
    assert cfg["file"] == {}
    assert cfg["columns"]["note"] == {}          # tukša kolonna kļūst par {}


def test_decimal_separator_validation():
    assert validate_config({"file": {"decimal_separator": ";"}, "columns": {"x": {}}})
    assert validate_config({"file": {"delimiter": ",", "decimal_separator": ","},
                            "columns": {"x": {}}})
    assert validate_config({"file": {"delimiter": ";", "decimal_separator": ","},
                            "columns": {"x": {}}}) == []

def test_new_types_in_config():
    assert validate_config({"columns": {"a": {"type": "boolean"}, "b": {"type": "datetime", "format": "%d.%m.%Y %H:%M"}}}) == []
    assert any("not supported" in p for p in bad({"type": "datetime", "max_date": "today"}))