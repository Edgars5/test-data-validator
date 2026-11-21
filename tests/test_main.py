from collections import Counter

from main import validate_file

CFG = {
    "file": {"type": "csv", "delimiter": ","},
    "columns": {
        "id": {"required": True, "nullable": False, "unique": True,
               "type": "string", "regex": "^CL[0-9]{4}$"},
        "age": {"required": True, "nullable": True, "type": "integer", "min": 0, "max": 120},
        "price": {"required": True, "nullable": True, "type": "float", "precision": 2},
        "born": {"required": True, "nullable": True, "type": "date", "min_date": "1900-01-01"},
        "country": {"required": True, "nullable": True},          # not in the file
    },
}
CSV = ("id,age,price,born\n"
       "CL0001,25,10.50,2000-01-01\n"
       ",30,10.5,2000-01-01\n"
       "CL0001,xx,10.5,2000-01-01\n"
       "CLX9,150,10.555,1850-01-01\n")


def test_one_planted_error_per_category(tmp_path):
    f = tmp_path / "d.csv"
    f.write_text(CSV, encoding="utf-8")
    result = validate_file(str(f), CFG, str(tmp_path / "out"))
    counts = Counter(e["category"] for e in result["errors"])
    assert counts == {"structural": 1, "completeness": 1, "uniqueness": 2,
                      "format": 2, "range": 2, "precision": 1}
    assert result["rows"] == 4 and result["header_row"] == 1
    assert result["report_path"].exists()


def test_progress_callback_reaches_one(tmp_path):
    f = tmp_path / "d.csv"
    f.write_text(CSV, encoding="utf-8")
    calls = []
    validate_file(str(f), CFG, str(tmp_path / "out"), progress=lambda x, t: calls.append(x))
    assert calls[-1] == 1.0 and calls == sorted(calls)