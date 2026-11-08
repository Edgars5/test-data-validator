from validators.common import make_error


def check_schema(df, columns_cfg):
    """Returns (errors, warnings). Missing required columns = structural error."""
    errors, warnings = [], []
    for name, rules in columns_cfg.items():
        if rules.get("required") and name not in df.columns:
            errors.append(make_error(None, name, "structural", "",
                                     "File is missing obligatory column"))
    for col in df.columns:
        if col not in columns_cfg:
            warnings.append(f"Column '{col}' is in the file but not in config")
    return errors, warnings