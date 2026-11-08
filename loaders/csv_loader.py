import pandas as pd

def trim_trailing_empty(df):
    """Drops fully empty rows at the end only, so row numbers above them stay correct."""
    non_empty = df.apply(lambda col: col.str.strip() != "").any(axis=1)
    if not non_empty.any():
        return df.iloc[0:0]
    return df.loc[:non_empty[non_empty].index[-1]]

def load_csv(path, delimiter=";", encoding="utf-8"):
    """Load a CSV as strings (no type guessing, no NA conversion)."""
    try:
        df = pd.read_csv(path, sep=delimiter, encoding=encoding, dtype=str,
                         keep_default_na=False, skip_blank_lines=False)
    except (UnicodeDecodeError, pd.errors.ParserError, OSError) as e:
        raise ValueError(f"UMP03: File cannot be read: {e}")
    return trim_trailing_empty(df)