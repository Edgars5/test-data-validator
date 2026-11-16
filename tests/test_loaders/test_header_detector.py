from loaders.header_detector import detect_header_row


def test_skips_title_and_empty_rows():
    rows = [["Report"], [None, None], ["ID", "Age", "City"], ["A", 1, "Riga"]]
    assert detect_header_row(rows) == 3


def test_header_in_first_row():
    assert detect_header_row([["ID", "Age"], ["A", 1]]) == 1


def test_returns_none_when_unsure():
    assert detect_header_row([["only a title"], ["x"]]) is None
    assert detect_header_row([]) is None
    assert detect_header_row([["ID", "Age"]]) is None      # no data after header