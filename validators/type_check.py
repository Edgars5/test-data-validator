import re
from datetime import datetime

from validators.common import make_error

INT_RE = re.compile(r"^[+-]?\d+$")
FLOAT_RE = re.compile(r"^[+-]?(\d+(\.\d*)?|\.\d+)$")
DEFAULT_DATE_FORMAT = "%Y-%m-%d"


def is_integer(value):
    return bool(INT_RE.match(value.strip()))


def is_float(value):
    return bool(FLOAT_RE.match(value.strip()))


def is_date(value, fmt=DEFAULT_DATE_FORMAT):
    try:
        datetime.strptime(value.strip(), fmt)
        return True
    except ValueError:
        return False


def check_types(df, columns_cfg, header_row=1):
    """Flags values that cannot be read as the declared type."""
    errors = []
    for name, rules in columns_cfg.items():
        col_type = rules.get("type")
        if name not in df.columns or col_type in (None, "string"):
            continue
        fmt = rules.get("format", DEFAULT_DATE_FORMAT)
        checks = {
            "integer": (is_integer, "Nav vesels skaitlis"),
            "float": (is_float, "Nav decimālskaitlis"),
            "date": (lambda v: is_date(v, fmt), f"Nepareizs datums (gaidāmais formāts {fmt})"),
        }
        if col_type not in checks:
            continue                      # unknown types are rejected at config validation
        func, message = checks[col_type]
        for idx, value in df[name].items():
            if value.strip() == "":
                continue                  # empty values are not judged here
            if not func(value):
                errors.append(make_error(idx + header_row + 1, name,
                                         "format", value, message))
    return errors