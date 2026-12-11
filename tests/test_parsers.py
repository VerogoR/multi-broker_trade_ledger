from ledger.parsers import parse_side, _parse_eu_float


def test_eu_number():
    assert _parse_eu_float("1 179,46") == 1179.46
    assert _parse_eu_float("243,41") == 243.41
    assert _parse_eu_float("78") == 78.0
    assert _parse_eu_float("1\u00a0179,46") == 1179.46
    assert _parse_eu_float("-5") == -5.0
    assert _parse_eu_float("abc") is None


def test_side():
    assert parse_side("B") == "BUY"
    assert parse_side("buy") == "BUY"
    assert parse_side("BUY") == "BUY"
    assert parse_side("S") == "SELL"
    assert parse_side("Sell") == "SELL"
    assert parse_side("SELL") == "SELL"
    assert parse_side("hold") is None
    assert parse_side("") is None
    assert parse_side(None) is None
