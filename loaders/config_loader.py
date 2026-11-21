from datetime import datetime
import yaml
from validators.date_check import resolve_limit
from validators.string_check import compile_pattern

FILE_TYPES = {"csv", "excel", "text"}
COLUMN_TYPES = {"string", "integer", "float", "date", "datetime", "boolean"}
MATCH_MODES = {"strict", "lenient"}
FILE_KEYS = {"type", "delimiter", "encoding", "sheet", "match_mode",
             "decimal_separator", "header_row"}
COLUMN_KEYS = {"required", "nullable", "unique", "type", "min", "max",
               "precision", "regex", "format", "min_date", "max_date"}
BOOL_KEYS = ("required", "nullable", "unique")
NUMERIC_TYPES = ("integer", "float")


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def valid_date_format(fmt):
    """True if fmt is a usable strptime/strftime format."""
    if not isinstance(fmt, str) or "%" not in fmt:
        return False
    try:
        datetime.strptime(datetime(2001, 2, 3).strftime(fmt), fmt)
        return True
    except ValueError:
        return False


def validate_file_section(file_cfg):
    problems = []
    if not isinstance(file_cfg, dict):
        return ["Section 'file' must be a mapping"]
    for key in file_cfg:
        if key not in FILE_KEYS:
            problems.append(f"File: unknown parameter '{key}'")
    if "type" in file_cfg and file_cfg["type"] not in FILE_TYPES:
        problems.append(f"File: unknown type '{file_cfg['type']}' "
                        f"(allowed: {', '.join(sorted(FILE_TYPES))})")
    if "delimiter" in file_cfg and not (isinstance(file_cfg["delimiter"], str)
                                        and file_cfg["delimiter"] != ""):
        problems.append("File: 'delimiter' must be a non-empty text")
    if "encoding" in file_cfg:
        import codecs
        try:
            codecs.lookup(str(file_cfg["encoding"]))
        except LookupError:
            problems.append(f"File: unknown encoding '{file_cfg['encoding']}'")
    if "match_mode" in file_cfg and file_cfg["match_mode"] not in MATCH_MODES:
        problems.append("File: 'match_mode' must be 'strict' or 'lenient'")

    sep = file_cfg.get("decimal_separator")
    if "decimal_separator" in file_cfg and sep not in (".", ","):
        problems.append("File: 'decimal_separator' must be '.' or ','")
    elif sep is not None and sep == file_cfg.get("delimiter"):
        problems.append("File: 'decimal_separator' and 'delimiter' must be different")

    if "sheet" in file_cfg and not (isinstance(file_cfg["sheet"], str) and file_cfg["sheet"]):
        problems.append("File: 'sheet' must be a text (put numbers in quotes)")
    if "header_row" in file_cfg:
        hr = file_cfg["header_row"]
        if not isinstance(hr, int) or isinstance(hr, bool) or hr < 1:
            problems.append("File: 'header_row' must be a whole number >= 1")

    return problems


def validate_column(name, rules):
    p = f"Column '{name}': "
    if not isinstance(rules, dict):
        return [p + "rules must be a mapping"]
    problems = []

    for key in rules:
        if key not in COLUMN_KEYS:
            problems.append(p + f"unknown parameter '{key}'")
    for key in BOOL_KEYS:
        if key in rules and not isinstance(rules[key], bool):
            problems.append(p + f"'{key}' must be true or false")

    col_type = rules.get("type")
    if col_type is not None and col_type not in COLUMN_TYPES:
        problems.append(p + f"unknown type '{col_type}' "
                            f"(allowed: {', '.join(sorted(COLUMN_TYPES))})")
        return problems                       # further checks depend on the type

    # numeric rules
    for key in ("min", "max"):
        if key in rules:
            if col_type not in NUMERIC_TYPES:
                problems.append(p + f"'{key}' requires type integer or float")
            elif not is_number(rules[key]):
                problems.append(p + f"'{key}' must be a number")
    if all(is_number(rules.get(k)) for k in ("min", "max")) and rules["min"] > rules["max"]:
        problems.append(p + "'min' is greater than 'max'")
    if "precision" in rules:
        pr = rules["precision"]
        if col_type not in NUMERIC_TYPES:
            problems.append(p + "'precision' requires type integer or float")
        elif not isinstance(pr, int) or isinstance(pr, bool) or pr < 0:
            problems.append(p + "'precision' must be a whole number >= 0")

    # regex
    if "regex" in rules:
        if col_type not in (None, "string"):
            problems.append(p + "'regex' requires type string")
        elif not isinstance(rules["regex"], str):
            problems.append(p + "'regex' must be a text")
        else:
            try:
                compile_pattern(rules["regex"])
            except ValueError as e:
                problems.append(p + str(e).replace("UMP02: ", ""))

    # date rules
    has_date_rule = any(k in rules for k in ("format", "min_date", "max_date"))

    if col_type == "datetime":
        for key in ("min_date", "max_date"):
            if key in rules:
                problems.append(p + f"'{key}' is not supported for type datetime (use type date)")
        if "format" in rules and not valid_date_format(rules["format"]):
            problems.append(p + f"invalid date format '{rules['format']}'")
    elif has_date_rule and col_type != "date":
        problems.append(p + "'format', 'min_date' and 'max_date' require type date "
                            "(format also works with datetime)")
    elif col_type == "date":
        fmt = rules.get("format", "%Y-%m-%d")
        if not valid_date_format(fmt):
            problems.append(p + f"invalid date format '{fmt}'")
        else:
            limits = {}
            for key in ("min_date", "max_date"):
                try:
                    limits[key] = resolve_limit(rules.get(key), fmt)
                except ValueError:
                    problems.append(p + f"'{key}' value '{rules[key]}' is not a valid date")
            if limits.get("min_date") and limits.get("max_date") \
                    and limits["min_date"] > limits["max_date"]:
                problems.append(p + "'min_date' is later than 'max_date'")
    return problems


def validate_config(cfg):
    """Returns a list of problems (empty list = config is valid)."""
    if not isinstance(cfg, dict):
        return ["Config must be a YAML mapping with sections 'file' and 'columns'"]
    problems = validate_file_section(cfg.get("file") or {})
    columns = cfg.get("columns")
    if not isinstance(columns, dict) or not columns:
        problems.append("Section 'columns' is missing or empty")
        return problems
    for name, rules in columns.items():
        problems += validate_column(name, rules if rules is not None else {})
    return problems


def load_config(path):
    """Reads and validates config.yaml. Raises ValueError with UMP01 / UMP02."""
    try:
        with open(path, encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
    except (OSError, UnicodeDecodeError) as e:
        raise ValueError(f"UMP01: File or configuration not found or not readable: {e}")
    except yaml.YAMLError as e:
        raise ValueError(f"UMP02: Configuration is not correct (YAML syntax): {e}")

    problems = validate_config(cfg)
    if problems:
        raise ValueError("UMP02: Configuration is not correct:\n  - " + "\n  - ".join(problems))
    cfg.setdefault("file", {})
    cfg["file"] = cfg["file"] or {}
    for rules in cfg["columns"]:
        if cfg["columns"][rules] is None:
            cfg["columns"][rules] = {}
    return cfg