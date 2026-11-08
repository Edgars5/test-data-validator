import sys
import yaml
from datetime import datetime
from pathlib import Path

from loaders.csv_loader import load_csv
from validators.schema_check import check_schema
from validators.null_check import check_nulls
from validators.common import number_errors
from validators.duplicate_check import check_duplicates
from report.excel_report import write_report
from validators.type_check import check_types
from validators.numeric_check import check_numeric
from validators.string_check import check_strings
from validators.date_check import check_dates
from loaders.config_loader import load_config



def run(data_path, config_path, out_dir="data/output"):
    cfg = load_config(config_path)
    file_cfg, columns_cfg = cfg["file"], cfg["columns"]

    df = load_csv(data_path, file_cfg.get("delimiter", ","),
                  file_cfg.get("encoding", "utf-8"))

    errors, warnings = check_schema(df, columns_cfg)
    errors += check_nulls(df, columns_cfg)
    errors += check_duplicates(df, columns_cfg)
    errors += check_types(df, columns_cfg)
    errors += check_numeric(df, columns_cfg)
    errors += check_strings(df, columns_cfg)
    errors += check_dates(df, columns_cfg)

    errors = number_errors(errors)

    Path(out_dir).mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = Path(out_dir) / f"{Path(data_path).stem}_{stamp}.xlsx"
    write_report(errors, warnings, Path(data_path).name, len(df), out)

    for e in errors:
        print(e["message"])
    print(f"Done: {len(errors)} errors. Report: {out}")


if __name__ == "__main__":
    try:
        run(sys.argv[1], sys.argv[2])
    except ValueError as e:        # UMP01, UMP02, UMP03 u.c. saprotami paziņojumi
        print(e)
        sys.exit(1)