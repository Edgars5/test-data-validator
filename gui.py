import shutil
import tempfile
import os
import subprocess
import sys
from collections import Counter
from io import BytesIO
from pathlib import Path

import pandas as pd
import streamlit as st
import yaml

from openpyxl import load_workbook

from loaders.config_loader import validate_config
from loaders.config_table import TYPES, config_to_table, dump_config, table_to_config
from main import SUPPORTED, load_data, validate_file
from report.excel_report import CATEGORIES

OUT_DIR = "data/output"
ENCODINGS = ["utf-8-sig", "utf-8", "cp1257", "cp1252", "latin-1"]
MATCH_MODES = ["strict", "lenient"]
XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

st.set_page_config(page_title="DQ Validator", layout="wide")

for key, value in {"rules_version": 0, "out_dir": OUT_DIR, "headers": [], "loaded_columns": {}, "result": None,
                   "cfg_path": "config.yaml", "opt_encoding": "utf-8-sig",
                   "opt_decsep": ".", "opt_match": "strict", "opt_delimiter": "",
                   "opt_manual_header": False, "opt_header_row": 1}.items():
    st.session_state.setdefault(key, value)




# ---------- helpers ----------
def to_temp(data, name, folder):
    path = Path(folder) / Path(name).name
    path.write_bytes(data)
    return str(path)


@st.cache_data(show_spinner=False)
def list_sheets(data):
    wb = load_workbook(BytesIO(data), read_only=True)
    try:
        return wb.sheetnames
    finally:
        wb.close()


@st.cache_data(show_spinner=False)
def preview(data, name, file_cfg):
    with tempfile.TemporaryDirectory() as tmp:
        df, header_row = load_data(to_temp(data, name, tmp), file_cfg)
    return df.head(10), list(df.columns), len(df), header_row


def reset_rules(headers):
    st.session_state.rules_df = config_to_table(st.session_state.loaded_columns, headers)
    st.session_state.rules_version += 1


def set_if_valid(widget_key, value, allowed=None):
    if allowed is None or value in allowed:
        st.session_state[widget_key] = value



def apply_config(cfg, label):
    if not isinstance(cfg, dict):
        raise ValueError("not a YAML mapping")
    file_cfg = cfg.get("file") or {}
    columns = cfg.get("columns") or {}

    new_columns = {str(k): (v if isinstance(v, dict) else {}) for k, v in columns.items()}
    st.session_state.loaded_columns = {
        str(k): (v if isinstance(v, dict) else {}) for k, v in columns.items()}
    st.session_state.loaded_columns = new_columns

    if "delimiter" in file_cfg:
        set_if_valid("opt_delimiter", str(file_cfg["delimiter"]))
    set_if_valid("opt_encoding", file_cfg.get("encoding"), ENCODINGS)
    set_if_valid("opt_decsep", file_cfg.get("decimal_separator"), (".", ","))
    set_if_valid("opt_match", file_cfg.get("match_mode"), MATCH_MODES)
    set_if_valid("opt_sheet", file_cfg.get("sheet"), st.session_state.get("sheet_names", []))
    hr = file_cfg.get("header_row")

    if isinstance(hr, int) and not isinstance(hr, bool) and hr >= 1:
        st.session_state.opt_manual_header = True
        st.session_state.opt_header_row = hr

    reset_rules(st.session_state.headers)

    st.session_state.cfg_msg = ("success", f"Loaded {label} ({len(columns)} columns)")


def apply_uploaded_config():
    up = st.session_state.get("cfg_upload")
    if up is None:
        return
    try:
        apply_config(yaml.safe_load(up.getvalue().decode("utf-8-sig")), f"'{up.name}'")
        st.session_state.cfg_path = up.name
    except (UnicodeDecodeError, yaml.YAMLError, ValueError) as e:
        st.session_state.cfg_msg = ("error", f"UMP02: cannot load '{up.name}': {e}")



def show_summary(result):
    errors = result["errors"]
    total = len(errors)
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Rows checked", result["rows"])
    m2.metric("Errors", total)
    m3.metric("Warnings", len(result["warnings"]))
    m4.metric("Header row", result["header_row"])

    counts = Counter(e["category"] for e in errors)
    names = CATEGORIES + [c for c in counts if c not in CATEGORIES]
    table = pd.DataFrame({
        "Category": names,
        "Errors": [counts.get(n, 0) for n in names],
        "Share %": [round(100 * counts.get(n, 0) / total, 1) if total else 0.0 for n in names],
    })
    left, right = st.columns(2)
    left.dataframe(table, hide_index=True)
    right.bar_chart(table.set_index("Category")["Errors"])

    for w in result["warnings"]:
        st.warning(w)
    if errors:
        df = pd.DataFrame(errors)[["no", "message", "row", "column", "category", "value"]]
        df["row"] = df["row"].astype("Int64")
        st.dataframe(df, hide_index=True)
    else:
        st.success("No errors found")
    st.download_button("Download Excel report", data=result["report_bytes"],
                       file_name=Path(result["report_path"]).name, mime=XLSX_MIME)
    st.caption(f"Report also saved to {result['report_path']}")


def pick_folder():
    """Opens a native folder dialog (tkinter ships with Python) in a separate process."""
    code = ("import tkinter as tk\nfrom tkinter import filedialog\n"
            "r = tk.Tk(); r.withdraw(); r.attributes('-topmost', True)\n"
            "print(filedialog.askdirectory())")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, encoding="utf-8",
                         env={**os.environ, "PYTHONIOENCODING": "utf-8"}).stdout.strip()
    if out:
        st.session_state.out_dir = out



# ---------- 1. data file ----------
st.title("DQ Validator")
st.header("1. Data file")
uploaded = st.file_uploader("Data file", type=["csv", "txt", "xlsx"])
if uploaded is None:
    st.info("Choose a CSV, TXT or Excel file to begin.")
    st.stop()

data = uploaded.getvalue()
file_type = SUPPORTED[Path(uploaded.name).suffix.lower()]
file_cfg = {"type": file_type}

c1, c2, c3 = st.columns(3)
if file_type == "excel":
    try:
        sheets = list_sheets(data)
    except Exception as e:
        st.error(f"UMP03: File cannot be read: {e}")
        st.stop()
    st.session_state.sheet_names = sheets
    if st.session_state.get("opt_sheet") not in sheets:
        st.session_state.opt_sheet = sheets[0]
    file_cfg["sheet"] = c1.selectbox("Sheet", sheets, key="opt_sheet")
    manual = c2.checkbox("Set header row manually", key="opt_manual_header")
    header_in = c3.number_input("Header row", min_value=1, step=1,
                                key="opt_header_row", disabled=not manual)
    if manual:
        file_cfg["header_row"] = int(header_in)
else:
    delimiter = c1.text_input("Delimiter", key="opt_delimiter",
                              placeholder="empty = default (, for CSV, tab for TXT)",
                              help="For a tab type \\t")
    if delimiter:
        file_cfg["delimiter"] = delimiter
    file_cfg["encoding"] = c2.selectbox("Encoding", ENCODINGS, key="opt_encoding")

d1, d2 = st.columns(2)
file_cfg["decimal_separator"] = d1.selectbox("Decimal separator", [".", ","], key="opt_decsep")
file_cfg["match_mode"] = d2.selectbox("Column name matching", MATCH_MODES, key="opt_match")

try:
    head, headers, n_rows, header_found = preview(data, uploaded.name, file_cfg)
except Exception as e:
    st.error(str(e))
    st.stop()

st.caption(f"{n_rows} data rows, {len(headers)} columns, header in row {header_found}")
with st.expander("Preview (first 10 rows)"):
    st.dataframe(head, hide_index=True)

# New file or new headers: rebuild the table from the loaded config (if any)
sig = (uploaded.name, tuple(headers))
if st.session_state.get("sig") != sig:
    st.session_state.sig = sig
    st.session_state.headers = headers
    st.session_state.result = None
    reset_rules(headers)



# ---------- 2. rules ----------
st.header("2. Rules")
st.file_uploader("Config file (YAML)", type=["yaml", "yml"], key="cfg_upload",
                 on_change=apply_uploaded_config)
msg = st.session_state.pop("cfg_msg", None)
if msg:
    (st.error if msg[0] == "error" else st.success)(msg[1])

edited = st.data_editor(
    st.session_state.rules_df,
    key=f"rules_editor_{st.session_state.rules_version}",
    num_rows="dynamic", hide_index=True,
    column_config={
        "column": st.column_config.TextColumn("Column", required=True),
        "required": st.column_config.CheckboxColumn("Required"),
        "nullable": st.column_config.CheckboxColumn("Nullable"),
        "unique": st.column_config.CheckboxColumn("Unique"),
        "type": st.column_config.SelectboxColumn("Type", options=TYPES, required=False),
        "min": st.column_config.NumberColumn("Min"),
        "max": st.column_config.NumberColumn("Max"),
        "precision": st.column_config.NumberColumn("Precision", min_value=0, step=1, format="%d"),
        "regex": st.column_config.TextColumn("Regex"),
        "format": st.column_config.TextColumn("Date format"),
        "min_date": st.column_config.TextColumn("Min date"),
        "max_date": st.column_config.TextColumn("Max date"),
    })
st.caption("Empty cell = that rule is not checked. Select a Type cell and press Delete to clear it.")

try:
    cfg = {"file": file_cfg, "columns": table_to_config(edited)}
    problems = validate_config(cfg)
except ValueError as e:
    cfg, problems = None, [str(e)]
if problems:
    st.warning("Config problems:\n\n" + "\n".join(f"- {p}" for p in problems))



o1, o2 = st.columns([4, 1], vertical_alignment="bottom")
o1.text_input("Report folder", key="out_dir",
              help="Created if it does not exist. Empty = data/output")
o2.button("Browse...", on_click=pick_folder)



st.caption(f"Save writes to '{st.session_state.cfg_path}' in the program folder "
           f"(the old file is backed up as .bak). Download YAML saves anywhere you choose.")

b1, b2, b3 = st.columns(3)
if b1.button("Save to config file", disabled=cfg is None):
    path = Path(st.session_state.cfg_path)
    try:
        if path.exists():
            shutil.copy2(path, path.with_name(path.name + ".bak"))
        path.write_text(dump_config(cfg["file"], cfg["columns"]), encoding="utf-8")
        st.success(f"Saved to '{path}'" + (" (with problems, see above)" if problems else ""))
    except OSError as e:
        st.error(f"UMP05: No permission to write '{path}': {e}")
b2.download_button("Download YAML",
                   data=dump_config(cfg["file"], cfg["columns"]) if cfg else "",
                   file_name="config.yaml", mime="text/yaml", disabled=cfg is None)
run = b3.button("Run validation", type="primary", disabled=bool(problems))



# ---------- 3. run and summary ----------
if run:
    bar = st.progress(0.0, text="Starting...")

    def update_bar(fraction, text):          # this is the callback
        bar.progress(fraction, text=text)

    try:
        with tempfile.TemporaryDirectory() as tmp:
            result = validate_file(to_temp(data, uploaded.name, tmp), cfg,
                                   st.session_state.out_dir.strip() or OUT_DIR,
                                   progress=update_bar)
            result["report_bytes"] = Path(result["report_path"]).read_bytes()
        st.session_state.result = result
    except ValueError as e:
        st.session_state.result = None
        st.error(str(e))
    finally:
        bar.empty()                          # remove the bar when finished

if st.session_state.result:
    st.header("3. Summary")
    show_summary(st.session_state.result)