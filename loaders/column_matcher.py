def normalize(name):
    """Case-insensitive, ignores extra spaces; '_' counts as a space."""
    return " ".join(str(name).replace("_", " ").split()).casefold()


def match_columns(df, columns_cfg, mode="strict"):
    """Renames file columns to the config names. Returns (df, warnings).

    strict  - names must match exactly, nothing is renamed.
    lenient - 'Client ID', 'client_id' and ' CLIENT  ID ' count as the same name.
    Columns without a match are left alone, so schema_check reports them.
    """
    warnings = []
    if mode != "lenient":
        return df, warnings
    by_norm = {}
    for col in df.columns:
        by_norm.setdefault(normalize(col), []).append(col)
    rename = {}
    for name in columns_cfg:
        if name in df.columns:
            continue
        candidates = [c for c in by_norm.get(normalize(name), [])
                      if c not in columns_cfg and c not in rename]
        if len(candidates) == 1:
            rename[candidates[0]] = name
            warnings.append(f"Column '{candidates[0]}' in file was matched to '{name}' in config")
        elif len(candidates) > 1:
            warnings.append(f"Column '{name}' matches several file columns "
                            f"({', '.join(candidates)}); not matched")
    return df.rename(columns=rename), warnings