import regex

from validators.common import make_error

MAX_PATTERN_LENGTH = 200     # garāki šabloni tiek noraidīti
MATCH_TIMEOUT = 0.5          # sekundes uz vienu vērtību


def compile_pattern(pattern):
    """Compiles a regex; raises ValueError (UMP02) if it is too long or invalid."""
    if len(pattern) > MAX_PATTERN_LENGTH:
        raise ValueError(f"UMP02: Regex is too long (max {MAX_PATTERN_LENGTH} characters)")
    try:
        return regex.compile(pattern)
    except regex.error as e:
        raise ValueError(f"UMP02: Invalid regex '{pattern}': {e}")


def check_strings(df, columns_cfg, header_row=1):
    """Flags values that do not fully match the column's regex."""
    errors = []
    for name, rules in columns_cfg.items():
        pattern = rules.get("regex")
        if name not in df.columns or not pattern:
            continue
        compiled = compile_pattern(pattern)
        for idx, value in df[name].items():
            if value.strip() == "":
                continue                      # tukšās vērtības neskata
            row = idx + header_row + 1
            try:
                matched = compiled.fullmatch(value, timeout=MATCH_TIMEOUT) is not None
            except TimeoutError:
                errors.append(make_error(
                    row, name, "format", value,
                    f"Regex check aborted (took too long), pattern '{pattern}'"))
                break                         # slikts šablons, nav jēgas turpināt kolonnu
            if not matched:
                errors.append(make_error(row, name, "format", value,
                                         f"Does not match the template '{pattern}'"))
    return errors