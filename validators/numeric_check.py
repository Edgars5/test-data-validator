from decimal import Decimal

from validators.common import make_error
from validators.type_check import is_integer, is_float


def decimals_count(value, sep="."):
    """Digits after the decimal point, counted from the original text."""
    text = value.strip()
    return len(text.split(sep)[1]) if sep in text else 0


def check_numeric(df, columns_cfg, header_row=1, decimal_separator="."):
    """Checks min / max / precision for integer and float columns."""
    errors = []
    for name, rules in columns_cfg.items():
        col_type = rules.get("type")
        if name not in df.columns or col_type not in ("integer", "float"):
            continue
        min_v, max_v, precision = rules.get("min"), rules.get("max"), rules.get("precision")
        if min_v is None and max_v is None and precision is None:
            continue
        if col_type == "integer":
            valid = is_integer
        else:
            valid = lambda v: is_float(v, decimal_separator)
        for idx, value in df[name].items():
            if value.strip() == "" or not valid(value):
                continue
            row = idx + header_row + 1
            number = Decimal(value.strip().replace(decimal_separator, "."))
            if min_v is not None and number < Decimal(str(min_v)):
                errors.append(make_error(row, name, "range", value,
                                         f"Number too small (min {min_v})"))
            if max_v is not None and number > Decimal(str(max_v)):
                errors.append(make_error(row, name, "range", value,
                                         f"Number too big (max {max_v})"))
            if precision is not None and decimals_count(value, decimal_separator) > precision:
                errors.append(make_error(row, name, "precision", value,
                                         f"Too many numbers behind comma (max {precision})"))
    return errors