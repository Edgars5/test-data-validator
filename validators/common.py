def make_error(row, column, category, value, description):
    """Single common error structure used by all validators."""
    return {"row": row, "column": column, "category": category,
            "value": value, "description": description}


def number_errors(errors):
    """Sort errors by row and add a running number and a formatted message."""
    ordered = sorted(errors, key=lambda e: (e["row"] or 0, str(e["column"])))
    result = []
    for n, e in enumerate(ordered, start=1):
        if e["row"] is None:
            msg = f"Kļūda {n} - {e['description']} (kolonna {e['column']})."
        else:
            msg = f"Kļūda {n} - {e['description']} {e['row']}. rindā ar {e['column']}."
        result.append({**e, "no": n, "message": msg})
    return result