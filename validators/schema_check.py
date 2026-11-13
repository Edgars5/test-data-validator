from validators.common import make_error


def check_schema(df, columns_cfg):
    """Returns (errors, warnings). Missing required columns = structural error."""
    errors, warnings = [], []
    for name, rules in columns_cfg.items():
        if name in df.columns:
            continue
        if rules.get("required"):
            errors.append(make_error(None, name, "structural", "",
                                     "File is missing obligatory column"))
        else:
            warnings.append(f"Column '{name}' is in config but not in the file")

    for col in df.columns:
        if col not in columns_cfg:
            warnings.append(f"Column '{col}' is in the file but not in config")
    return errors, warnings