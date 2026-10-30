import pandas as pd


def load_csv(path, delimiter=";", encoding="utf-8"):
    """Load a CSV as strings (no type guessing, no NA conversion)."""
    try:
        return pd.read_csv(path, sep=delimiter, encoding=encoding,
                           dtype=str, keep_default_na=False)
    except (UnicodeDecodeError, pd.errors.ParserError, OSError) as e:
        raise ValueError(f"UMP03: File cannot be read: {e}")