import csv


def _fixed(x, decimals: int) -> str:
    return f"{x:.{decimals}f}"


def _num(x) -> str:
    if x is None:
        return ""
    if x == int(x):
        return str(int(x))
    s = repr(x)
    if "e" in s or "E" in s:
        s = f"{x:.10f}".rstrip("0").rstrip(".")
    return s


def write_ledger(path, trades):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "trade_id", "broker", "executed_at_utc", "ticker", "side",
            "quantity", "price", "currency", "fee", "price_usd", "fee_usd",
            "fx_rate", "fx_date", "source_file", "source_row",
        ])
        for t in trades:
            w.writerow([
                t.trade_id,
                t.broker,
                t.executed_at_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
                t.ticker,
                t.side,
                _num(t.quantity),
                _num(t.price),
                t.currency,
                _num(t.fee),
                _fixed(t.price_usd, 4),
                _fixed(t.fee_usd, 4),
                _fixed(t.fx_rate, 6),
                t.fx_date,
                t.source_file,
                t.source_row,
            ])


def write_pnl(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "ticker", "buys", "sells", "quantity_bought", "quantity_sold",
            "realized_pnl_usd", "fees_usd", "open_quantity",
        ])
        for r in rows:
            w.writerow([
                r["ticker"],
                r["buys"],
                r["sells"],
                _num(r["quantity_bought"]),
                _num(r["quantity_sold"]),
                _fixed(r["realized_pnl_usd"], 2),
                _fixed(r["fees_usd"], 2),
                _num(r["open_quantity"]),
            ])


def write_anomalies(path, anomalies):
    anomalies = sorted(anomalies, key=lambda a: (a.source_file, a.source_row))
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["source_file", "source_row", "reason", "raw"])
        for a in anomalies:
            w.writerow([a.source_file, a.source_row, a.reason, a.raw])
