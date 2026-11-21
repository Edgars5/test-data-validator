import pandas as pd
import yaml

TYPES = ["string", "integer", "float", "date", "datetime", "boolean"]
RULE_COLUMNS = ["column", "required", "nullable", "unique", "type", "min", "max",
                "precision", "regex", "format", "min_date", "max_date"]
TEXT_KEYS = ("regex", "format", "min_date", "max_date")


def _blank(v):
    if v is None:
        return True
    if isinstance(v, float) and pd.isna(v):
        return True
    return isinstance(v, str) and v.strip() == ""


def _flag(v, default):
    return default if _blank(v) else bool(v)


def _num(v):
    f = float(v)
    return int(f) if f.is_integer() else f


def config_to_table(columns_cfg, headers):
    """One row per file header, then config columns that are not in the file.

    New columns (not in the config) start as required, nullable, not unique, no other rules.
    """
    names = list(headers) + [c for c in columns_cfg if c not in headers]
    rows = []
    for name in names:
        known = name in columns_cfg
        r = columns_cfg.get(name) or {}
        row = {"column": name,
               "required": bool(r.get("required", not known)),
               "nullable": bool(r.get("nullable", True)),
               "unique": bool(r.get("unique", False)),
               "type": r.get("type"),
               "min": r.get("min"), "max": r.get("max"), "precision": r.get("precision")}
        for key in TEXT_KEYS:
            row[key] = "" if r.get(key) is None else str(r[key])
        rows.append(row)
    df = pd.DataFrame(rows, columns=RULE_COLUMNS)
    for key in ("min", "max", "precision"):
        df[key] = pd.to_numeric(df[key], errors="coerce")
    return df


def table_to_config(df):
    """Rules table -> the 'columns' dict. Empty cells mean 'no such rule'."""
    columns = {}
    for _, row in df.iterrows():
        if _blank(row["column"]):
            continue
        name = str(row["column"]).strip()
        if name in columns:
            raise ValueError(f"Column '{name}' appears more than once in the rules table")
        rules = {"required": _flag(row["required"], False),
                 "nullable": _flag(row["nullable"], True),
                 "unique": _flag(row["unique"], False)}
        if not _blank(row["type"]):
            rules["type"] = row["type"]
        for key in ("min", "max"):
            if not _blank(row[key]):
                rules[key] = _num(row[key])
        if not _blank(row["precision"]):
            rules["precision"] = int(row["precision"])
        for key in TEXT_KEYS:
            if not _blank(row[key]):
                rules[key] = str(row[key])
        columns[name] = rules
    return columns


def dump_config(file_cfg, columns_cfg):
    return yaml.safe_dump({"file": file_cfg, "columns": columns_cfg},
                          allow_unicode=True, sort_keys=False)