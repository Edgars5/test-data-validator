from validators.common import make_error, number_errors


def test_numbering_sorting_and_messages():
    errors = [
        make_error(5, "age", "range", "9", "Skaitlis par lielu"),
        make_error(None, "id", "structural", "", "Faila trūkst obligātās kolonnas"),
        make_error(2, "id", "completeness", "", "Nav vērtības"),
    ]
    out = number_errors(errors)
    assert [e["no"] for e in out] == [1, 2, 3]
    assert [e["row"] for e in out] == [None, 2, 5]            # errors without a row come first
    assert out[1]["message"] == "Error 2 - Nav vērtības 2. row id."
    assert out[0]["message"].startswith("Error 1 - ")