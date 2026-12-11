from collections import defaultdict, deque

from .models import Anomaly


def compute_pnl(trades):
    by_ticker = defaultdict(list)
    for t in trades:
        by_ticker[t.ticker].append(t)

    pnl_rows, anomalies = [], []

    for ticker in sorted(by_ticker.keys()):
        lots = deque()
        buys = 0
        sells = 0
        qty_bought = 0.0
        qty_sold = 0.0
        matched_sold = 0.0
        realized = 0.0
        fees = 0.0

        for t in by_ticker[ticker]:
            fees += t.fee_usd
            if t.side == "BUY":
                buys += 1
                qty_bought += t.quantity
                lots.append([t.quantity, t.price_usd])
            else:
                sells += 1
                qty_sold += t.quantity
                remaining = t.quantity
                while remaining > 1e-12 and lots:
                    lot = lots[0]
                    matched = min(remaining, lot[0])
                    realized += matched * (t.price_usd - lot[1])
                    lot[0] -= matched
                    remaining -= matched
                    matched_sold += matched
                    if lot[0] <= 1e-12:
                        lots.popleft()
                if remaining > 1e-12:
                    anomalies.append(Anomaly(
                        t.source_file, t.source_row, "sell_exceeds_holdings", t.raw))

        pnl_rows.append({
            "ticker": ticker,
            "buys": buys,
            "sells": sells,
            "quantity_bought": qty_bought,
            "quantity_sold": qty_sold,
            "realized_pnl_usd": realized - fees,
            "fees_usd": fees,
            "open_quantity": qty_bought - matched_sold,
        })

    return pnl_rows, anomalies
