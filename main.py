import sys
from datetime import datetime
from pathlib import Path

from loaders.config_loader import load_config
from loaders.csv_loader import load_csv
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
    if not Path(data_path).is_file():
        raise ValueError(f"UMP01: File or configuration not found or not readable: {data_path}")
    file_type = detect_type(data_path, file_cfg)
    encoding = file_cfg.get("encoding", "utf-8")
    if file_type == "csv":
        return load_csv(data_path, file_cfg.get("delimiter", ","), encoding)
    if file_type == "text":                       # pagaidām tas pats ielādētājs, cits noklusētais atdalītājs
        return load_csv(data_path, file_cfg.get("delimiter", "\t"), encoding)
    raise ValueError("UMP04: This file type is not supported yet")



def run(data_path, config_path, out_dir="data/output"):
    cfg = load_config(config_path)
    file_cfg, columns_cfg = cfg["file"], cfg["columns"]

    sep = file_cfg.get("decimal_separator", ".")

    df = load_data(data_path, file_cfg)

    errors, warnings = check_schema(df, columns_cfg)
    errors += check_nulls(df, columns_cfg)
    errors += check_duplicates(df, columns_cfg)
    errors += check_types(df, columns_cfg, decimal_separator=sep)
    errors += check_numeric(df, columns_cfg, decimal_separator=sep)
    errors += check_strings(df, columns_cfg)
    errors += check_dates(df, columns_cfg)

    errors = number_errors(errors)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = Path(out_dir) / f"{Path(data_path).stem}_{stamp}.xlsx"
    try:
        Path(out_dir).mkdir(parents=True, exist_ok=True)
        write_report(errors, warnings, Path(data_path).name, len(df), out)
    except PermissionError:
        raise ValueError(f"UMP05: No permission to write to folder '{out_dir}'")

    for e in errors:
        print(e["message"])
    print(f"Done: {len(errors)} errors. Report: {out}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(USAGE)
        sys.exit(2)
    try:
        run(*sys.argv[1:4])
    except ValueError as e:
        print(e)
        sys.exit(1)