from datetime import datetime, timezone

from ledger.models import Trade
from ledger.pnl import compute_pnl


def _mk(ticker, side, qty, price_usd, fee_usd=0.0, row=1):
    return Trade(
        broker="A",
        source_row=row,
        source_file="broker_a.csv",
        executed_at_utc=datetime(2026, 1, 1, tzinfo=timezone.utc),
        ticker=ticker,
        side=side,
        quantity=qty,
        price=price_usd,
        currency="USD",
        fee=fee_usd,
        raw="",
        fx_rate=1.0,
        fx_date="2026-01-01",
        price_usd=price_usd,
        fee_usd=fee_usd,
    )


def test_pnl_basic():
    trades = [
        _mk("AAPL", "BUY", 10, 100.0, row=1),
        _mk("AAPL", "SELL", 5, 110.0, row=2),
    ]
    rows, anomalies = compute_pnl(trades)
    assert anomalies == []
    r = rows[0]
    assert r["buys"] == 1 and r["sells"] == 1
    assert r["quantity_bought"] == 10
    assert r["quantity_sold"] == 5
    assert r["realized_pnl_usd"] == 50.0
    assert r["open_quantity"] == 5
    assert r["fees_usd"] == 0.0


def test_pnl_fees():
    trades = [
        _mk("AAPL", "BUY", 10, 100.0, fee_usd=1.0, row=1),
        _mk("AAPL", "SELL", 5, 110.0, fee_usd=2.0, row=2),
    ]
    rows, _ = compute_pnl(trades)
    assert rows[0]["realized_pnl_usd"] == 47.0
    assert rows[0]["fees_usd"] == 3.0


def test_pnl_exceeds():
    trades = [
        _mk("AAPL", "BUY", 10, 100.0, row=1),
        _mk("AAPL", "SELL", 15, 110.0, row=2),
    ]
    rows, anomalies = compute_pnl(trades)
    assert len(anomalies) == 1
    assert anomalies[0].reason == "sell_exceeds_holdings"
    assert anomalies[0].source_row == 2
    r = rows[0]
    assert r["realized_pnl_usd"] == 100.0
    assert r["quantity_sold"] == 15
    assert r["open_quantity"] == 0


def test_pnl_fee_on_open_position():
    trades = [
        _mk("AAPL", "BUY", 10, 100.0, fee_usd=5.0, row=1),
        _mk("AAPL", "SELL", 5, 110.0, fee_usd=0.0, row=2),
    ]
    rows, _ = compute_pnl(trades)
    assert rows[0]["realized_pnl_usd"] == 45.0
    assert rows[0]["open_quantity"] == 5
