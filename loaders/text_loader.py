from loaders.csv_loader import load_csv

DEFAULT_DELIMITER = "\t"


def load_text(path, delimiter=None, encoding="utf-8-sig"):
    """Loads a delimited TXT file (tab, ; or | ...) as strings.

    Returns the same kind of DataFrame as load_csv. If no delimiter is given, a tab is used.
    """
    if not delimiter:
        delimiter = DEFAULT_DELIMITER
    if delimiter == "\\t":            # '\t' in single quotes in YAML arrives as backslash + t
        delimiter = "\t"
    return load_csv(path, delimiter, encoding)