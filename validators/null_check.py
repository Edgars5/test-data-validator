from validators.common import make_error


def check_nulls(df, columns_cfg, header_row=1):
    """Flags empty / whitespace-only cells in columns with nullable: false."""
    errors = []
    for name, rules in columns_cfg.items():
        if name not in df.columns or rules.get("nullable", True):
            continue
        mask = df[name].str.strip() == ""
        for idx in df.index[mask]:
            errors.append(make_error(idx + header_row + 1, name, "completeness",
                                     df.at[idx, name], "Nav vērtības"))
    return errors