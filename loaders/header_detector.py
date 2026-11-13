def _filled(row):
    return [c for c in row if c is not None and str(c).strip() != ""]


def detect_header_row(rows, max_scan=30):
    """Finds the header among the first rows (raw cell values).

    Header = first row where every column of the table is filled and
    every cell is text. Titles above the table (1 filled cell) and empty
    rows are skipped. Returns a 1-based row number, or None if not sure.
    """
    scan = rows[:max_scan]
    filled = [_filled(r) for r in scan]
    width = max((len(f) for f in filled), default=0)
    if width < 2:
        return None
    for i, cells in enumerate(filled):
        if len(cells) != width:
            continue
        if not all(isinstance(c, str) for c in cells):
            continue
        # there must be data after the header
        if any(filled[j] for j in range(i + 1, len(rows)) if j < len(filled)) \
                or any(_filled(r) for r in rows[i + 1:]):
            return i + 1
    return None