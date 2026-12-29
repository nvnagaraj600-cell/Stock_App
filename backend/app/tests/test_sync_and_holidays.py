from app.services.column_mapping import number, integer


def test_number_validation():
    assert number("1,234.50") == 1234.5
    assert number("#N/A") is None
    assert integer("42") == 42
