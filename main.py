import sys
from datetime import datetime
from pathlib import Path

from loaders.config_loader import load_config
from loaders.csv_loader import load_csv
from loaders.text_loader import load_text
from loaders.excel_loader import load_excel
from loaders.column_matcher import match_columns
from validators.common import number_errors
from validators.schema_check import check_schema
from validators.null_check import check_nulls
from validators.duplicate_check import check_duplicates
from validators.type_check import check_types
from validators.numeric_check import check_numeric
from validators.string_check import check_strings
from validators.date_check import check_dates
from report.excel_report import write_report



USAGE = "Usage: python main.py <data_file> <config.yaml> [output_folder]"
SUPPORTED = {".csv": "csv", ".txt": "text", ".xlsx": "excel"}



def detect_type(data_path, file_cfg):
    ext = Path(data_path).suffix.lower()
    if ext not in SUPPORTED:
        raise ValueError(f"UMP04: File extension '{ext}' is not supported "
                         f"(use .csv, .txt or .xlsx)")
    return file_cfg.get("type") or SUPPORTED[ext]



def load_data(data_path, file_cfg):
    """Returns (DataFrame, header_row) where header_row is the row number in the file."""
    if not Path(data_path).is_file():
        raise ValueError(f"UMP01: File or configuration not found or not readable: {data_path}")
    file_type = detect_type(data_path, file_cfg)
    encoding = file_cfg.get("encoding", "utf-8")
    if file_type == "excel":
        return load_excel(data_path, file_cfg.get("sheet"), file_cfg.get("header_row"),
                          file_cfg.get("decimal_separator", "."))
    if file_type == "text":
        return load_text(data_path, file_cfg.get("delimiter"), encoding), 1
    return load_csv(data_path, file_cfg.get("delimiter", ","), encoding), 1



def validate_file(data_path, cfg, out_dir="data/output", progress=None):
    """Whole pipeline for an already validated config dict. Used by the CLI and the GUI.

    progress is optional: a function progress(fraction, text), called between the stages.
    """
    def step(fraction, text):
        if progress:                      # only report if someone is listening
            progress(fraction, text)

    file_cfg = cfg.get("file") or {}
    columns_cfg = cfg["columns"]
    sep = file_cfg.get("decimal_separator", ".")

    step(0.0, "Loading file...")
    df, header_row = load_data(data_path, file_cfg)

    step(0.2, "Matching columns...")
    df, match_warnings = match_columns(df, columns_cfg, file_cfg.get("match_mode", "strict"))

    step(0.3, "Checking structure...")
    errors, warnings = check_schema(df, columns_cfg)
    warnings = match_warnings + warnings

    h = header_row
    checks = [
        ("Checking empty values...", lambda: check_nulls(df, columns_cfg, h)),
        ("Checking duplicates...", lambda: check_duplicates(df, columns_cfg, h)),
        ("Checking data types...", lambda: check_types(df, columns_cfg, h, decimal_separator=sep)),
        ("Checking numbers...", lambda: check_numeric(df, columns_cfg, h, decimal_separator=sep)),
        ("Checking text patterns...", lambda: check_strings(df, columns_cfg, h)),
        ("Checking dates...", lambda: check_dates(df, columns_cfg, h)),
    ]
    for i, (label, check) in enumerate(checks):
        step(0.35 + 0.5 * i / len(checks), label)    # moves from 35% towards 85%
        errors += check()
    errors = number_errors(errors)

    step(0.9, "Writing report...")
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = Path(out_dir) / f"{Path(data_path).stem}_{stamp}.xlsx"
    try:
        Path(out_dir).mkdir(parents=True, exist_ok=True)
        write_report(errors, warnings, Path(data_path).name, len(df), out)
    except PermissionError:
        raise ValueError(f"UMP05: No permission to write to folder '{out_dir}'")

    step(1.0, "Done")
    return {"errors": errors, "warnings": warnings, "rows": len(df),
            "header_row": header_row, "report_path": out,
            "file_name": Path(data_path).name}


def run(data_path, config_path, out_dir="data/output"):
    cfg = load_config(config_path)
    result = validate_file(data_path, cfg, out_dir)
    for e in result["errors"]:
        print(e["message"])
    for w in result["warnings"]:
        print("Warning:", w)
    print(f"Done: {len(result['errors'])} errors. Report: {result['report_path']}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(USAGE)
        sys.exit(2)
    try:
        run(*sys.argv[1:4])
    except ValueError as e:                       # UMP
        print(e)
        sys.exit(1)