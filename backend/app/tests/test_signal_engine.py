import pytest
from app.services.signal_engine import evaluate_signals


@pytest.mark.parametrize("values,expected", [
    (("BUY","BUY","BUY","BUY"), "BUY"),
    (("SELL","SELL","SELL","SELL"), "SELL"),
    (("BUY","BUY","SELL","BUY"), "HOLD"),
    (("BUY","SELL","BUY","SELL"), "HOLD"),
    ((" SELL "," sell ","SELL","sell"), "SELL"),
    (("", "BUY", "BUY", "BUY"), "HOLD"),
    (("#N/A", "BUY", "BUY", "BUY"), "HOLD"),
])
def test_signal_evaluation(values, expected):
    signal, _ = evaluate_signals(*values)
    assert signal == expected
