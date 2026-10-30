from validators.common import make_error


def check_duplicates(df, columns_cfg, header_row=1):
    """Flags every row whose value repeats in columns with unique: true."""
    errors = []
    for name, rules in columns_cfg.items():
        if name not in df.columns or not rules.get("unique", False):
            continue
        col = df[name]
        mask = col.str.strip() != ""                # tukšas vērtības ignorē
        dup = col[mask & col.duplicated(keep=False)]
        for value, group in dup.groupby(dup):
            rows = [i + header_row + 1 for i in group.index]
            for r in rows:
                others = ", ".join(str(x) for x in rows if x != r)
                errors.append(make_error(
                    r, name, "uniqueness", value,
                    f"Dublēta vērtība '{value}' (atkārtojas arī {others}. rindā)"))
    return errors