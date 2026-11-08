from datetime import datetime, date

from validators.common import make_error
from validators.type_check import DEFAULT_DATE_FORMAT


def parse_date(value, fmt):
    """Returns a date, or None if the value does not match the format."""
    try:
        return datetime.strptime(value.strip(), fmt).date()
    except ValueError:
        return None


def resolve_limit(limit, fmt, today=None):
    """Turns a config limit into a date. Accepts 'today', a date object or a text in the column format / ISO."""
    if limit is None:
        return None
    if isinstance(limit, datetime):
        return limit.date()
    if isinstance(limit, date):               # YAML reads 2020-01-01 as a date automatically
        return limit
    text = str(limit).strip()
    if text.lower() == "today":
        return today or date.today()
    for f in (fmt, DEFAULT_DATE_FORMAT):
        parsed = parse_date(text, f)
        if parsed:
            return parsed
    raise ValueError(f"UMP02: Invalid date limit '{limit}'")


def check_dates(df, columns_cfg, header_row=1, today=None):
    """Flags dates before min_date or after max_date in date columns."""
    errors = []
    for name, rules in columns_cfg.items():
        if name not in df.columns or rules.get("type") != "date":
            continue
        fmt = rules.get("format", DEFAULT_DATE_FORMAT)
        min_d = resolve_limit(rules.get("min_date"), fmt, today)
        max_d = resolve_limit(rules.get("max_date"), fmt, today)
        if min_d is None and max_d is None:
            continue
        for idx, value in df[name].items():
            if value.strip() == "":
                continue                      # tukšās vērtības neskata
            d = parse_date(value, fmt)
            if d is None:
                continue                      # nepareizu formātu atzīmē type_check
            row = idx + header_row + 1
            if min_d and d < min_d:
                errors.append(make_error(row, name, "range", value,
                                         f"Date too soon (min {min_d.isoformat()})"))
            if max_d and d > max_d:
                errors.append(make_error(row, name, "range", value,
                                         f"Date too late (max {max_d.isoformat()})"))
    return errors