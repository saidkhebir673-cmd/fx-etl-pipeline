from etl.pipeline import transform

FAKE = {
    "base_code": "USD",
    "time_last_update_unix": 1764201600,
    "rates": {"EUR": 0.86, "TND": 2.95, "XXX": 5.0, "GBP": "bad", "CAD": -1},
}


def test_keeps_only_valid_target_currencies():
    df = transform(FAKE, targets=["EUR", "TND", "GBP", "CAD"])
    assert set(df["target_currency"]) == {"EUR", "TND"}


def test_columns_and_base():
    df = transform(FAKE, targets=["EUR", "TND"])
    assert list(df.columns) == ["rate_date", "base_currency", "target_currency", "rate"]
    assert (df["base_currency"] == "USD").all()
