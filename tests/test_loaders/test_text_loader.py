import pytest

from loaders.text_loader import load_text


def test_default_delimiter_is_tab(tmp_path):
    f = tmp_path / "a.txt"
    f.write_text("id\tname\nA\tŠķirne\n", encoding="utf-8")
    df = load_text(f)
    assert list(df.columns) == ["id", "name"]
    assert df.iloc[0, 1] == "Šķirne"


def test_custom_delimiters(tmp_path):
    f = tmp_path / "b.txt"
    f.write_text("id|name\nA|B\n", encoding="utf-8")
    assert list(load_text(f, "|").columns) == ["id", "name"]
    g = tmp_path / "c.txt"
    g.write_text("id;name\nA;B\n", encoding="utf-8")
    assert list(load_text(g, ";").columns) == ["id", "name"]


def test_literal_backslash_t_means_tab(tmp_path):
    f = tmp_path / "d.txt"
    f.write_text("id\tname\nA\tB\n", encoding="utf-8")
    assert list(load_text(f, "\\t").columns) == ["id", "name"]


def test_blank_line_keeps_row_numbers(tmp_path):
    f = tmp_path / "e.txt"
    f.write_text("id\tage\nA\t1\n\nB\t2\n", encoding="utf-8")
    assert len(load_text(f)) == 3


def test_unreadable_file_gives_ump03(tmp_path):
    f = tmp_path / "bad.txt"
    f.write_bytes(b"id\n\xff\xfe\n")
    with pytest.raises(ValueError, match="UMP03"):
        load_text(f)