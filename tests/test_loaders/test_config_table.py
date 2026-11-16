import pytest
import yaml

from loaders.config_loader import validate_config
from loaders.config_table import config_to_table, table_to_config, dump_config

COLUMNS = {
    "id": {"required": True, "nullable": False, "unique": True,
           "type": "string", "regex": "^CL[0-9]{4}$"},
    "age": {"required": True, "nullable": False, "unique": False,
            "type": "integer", "min": 0, "max": 120},
    "born": {"required": False, "nullable": True, "unique": False, "type": "date",
             "format": "%Y-%m-%d", "min_date": "1900-01-01", "max_date": "today"},
}


def test_round_trip_keeps_all_rules():
    df = config_to_table(COLUMNS, ["id", "age", "born"])
    assert table_to_config(df) == COLUMNS


def test_new_headers_get_defaults_and_extra_config_columns_are_kept():
    df = config_to_table({"old": {"type": "string"}}, ["a", "b"])
    assert list(df["column"]) == ["a", "b", "old"]
    assert table_to_config(df)["a"] == {"required": True, "nullable": True, "unique": False}
    assert table_to_config(df)["old"]["type"] == "string"


def test_duplicate_names_rejected_and_blank_rows_skipped():
    df = config_to_table({}, ["a", "a"])
    with pytest.raises(ValueError):
        table_to_config(df)
    df = config_to_table({}, ["a", ""])
    assert list(table_to_config(df)) == ["a"]


def test_dumped_yaml_loads_back_and_is_valid():
    file_cfg = {"type": "text", "delimiter": "\\t", "encoding": "utf-8-sig",
                "decimal_separator": ",", "match_mode": "lenient"}
    text = dump_config(file_cfg, COLUMNS)
    loaded = yaml.safe_load(text)
    assert loaded == {"file": file_cfg, "columns": COLUMNS}
    assert validate_config(loaded) == []