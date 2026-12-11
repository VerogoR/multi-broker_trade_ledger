import json
import os
from datetime import datetime, timezone

from .models import Trade, Anomaly

KNOWN_CURRENCIES = {"USD", "EUR", "PLN", "CHF", "GBP"}


def parse_side(s):
    if s is None:
        return None
    u = s.strip().upper()
    if u in ("BUY", "B"):
        return "BUY"
    if u in ("SELL", "S"):
        return "SELL"
    return None


def _parse_plain_float(s):
    if s is None or s.strip() == "":
        return None
    try:
        return float(s.strip())
    except ValueError:
        return None


def _parse_eu_float(s):
    if s is None:
        return None
    s = s.strip()
    if s == "":
        return None
    s = s.replace("\u00a0", "").replace(" ", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def parse_broker_a(path):
    source_file = os.path.basename(path)
    trades, anomalies = [], []
    with open(path, encoding="utf-8-sig", newline="") as f:
        lines = f.readlines()

    for idx, line in enumerate(lines):
        line_no = idx + 1
        raw = line.rstrip("\r\n")
        if line_no == 1:
            continue
        if raw.strip() == "":
            continue
        parts = raw.split(",")
        if len(parts) != 6:
            anomalies.append(Anomaly(source_file, line_no, "unparseable_number", raw))
            continue

        date_s, sym_s, side_s, qty_s, price_s, fee_s = [p.strip() for p in parts]

        try:
            dt = datetime.strptime(date_s, "%m/%d/%Y").replace(tzinfo=timezone.utc)
        except ValueError:
            anomalies.append(Anomaly(source_file, line_no, "bad_date", raw))
            continue

        ticker = sym_s.upper()
        if not ticker:
            anomalies.append(Anomaly(source_file, line_no, "missing_ticker", raw))
            continue

        side = parse_side(side_s)
        if side is None:
            anomalies.append(Anomaly(source_file, line_no, "bad_side", raw))
            continue

        qty = _parse_plain_float(qty_s)
        if qty is None:
            anomalies.append(Anomaly(source_file, line_no, "unparseable_number", raw))
            continue
        if qty <= 0:
            anomalies.append(Anomaly(source_file, line_no, "non_positive_quantity", raw))
            continue

        price = _parse_plain_float(price_s)
        if price is None:
            anomalies.append(Anomaly(source_file, line_no, "unparseable_number", raw))
            continue
        if price <= 0:
            anomalies.append(Anomaly(source_file, line_no, "non_positive_price", raw))
            continue

        if fee_s == "":
            fee = 0.0
        else:
            fee = _parse_plain_float(fee_s)
            if fee is None:
                anomalies.append(Anomaly(source_file, line_no, "unparseable_number", raw))
                continue

        trades.append(Trade(
            broker="A",
            source_row=line_no,
            source_file=source_file,
            executed_at_utc=dt,
            ticker=ticker,
            side=side,
            quantity=qty,
            price=price,
            currency="USD",
            fee=fee,
            raw=raw,
        ))

    return trades, anomalies


def parse_broker_b(path):
    source_file = os.path.basename(path)
    trades, anomalies = [], []
    with open(path, encoding="utf-8-sig", newline="") as f:
        lines = f.readlines()

    for idx, line in enumerate(lines):
        line_no = idx + 1
        raw = line.rstrip("\r\n")
        if line_no == 1:
            continue
        if raw.strip() == "":
            continue
        parts = raw.split(";")
        if len(parts) != 7:
            anomalies.append(Anomaly(source_file, line_no, "unparseable_number", raw))
            continue

        date_s, inst_s, dir_s, qty_s, price_s, ccy_s, fee_s = [p.strip() for p in parts]

        try:
            dt = datetime.strptime(date_s, "%d.%m.%Y").replace(tzinfo=timezone.utc)
        except ValueError:
            anomalies.append(Anomaly(source_file, line_no, "bad_date", raw))
            continue

        ticker = inst_s.upper()
        if "." in ticker:
            ticker = ticker.rsplit(".", 1)[0]
        if not ticker:
            anomalies.append(Anomaly(source_file, line_no, "missing_ticker", raw))
            continue

        side = parse_side(dir_s)
        if side is None:
            anomalies.append(Anomaly(source_file, line_no, "bad_side", raw))
            continue

        qty = _parse_eu_float(qty_s)
        if qty is None:
            anomalies.append(Anomaly(source_file, line_no, "unparseable_number", raw))
            continue
        if qty <= 0:
            anomalies.append(Anomaly(source_file, line_no, "non_positive_quantity", raw))
            continue

        price = _parse_eu_float(price_s)
        if price is None:
            anomalies.append(Anomaly(source_file, line_no, "unparseable_number", raw))
            continue
        if price <= 0:
            anomalies.append(Anomaly(source_file, line_no, "non_positive_price", raw))
            continue

        currency = ccy_s.upper()
        if currency not in KNOWN_CURRENCIES:
            anomalies.append(Anomaly(source_file, line_no, "unknown_currency", raw))
            continue

        if fee_s == "":
            fee = 0.0
        else:
            fee = _parse_eu_float(fee_s)
            if fee is None:
                anomalies.append(Anomaly(source_file, line_no, "unparseable_number", raw))
                continue

        trades.append(Trade(
            broker="B",
            source_row=line_no,
            source_file=source_file,
            executed_at_utc=dt,
            ticker=ticker,
            side=side,
            quantity=qty,
            price=price,
            currency=currency,
            fee=fee,
            raw=raw,
        ))

    return trades, anomalies


def parse_broker_c(path):
    source_file = os.path.basename(path)
    trades, anomalies = [], []
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    fill_no = 0
    for order in data.get("orders", []):
        order_side = parse_side(order.get("side"))
        symbol = (order.get("symbol") or "").strip().upper()
        if "." in symbol:
            symbol = symbol.rsplit(".", 1)[0]
        currency = (order.get("currency") or "").strip().upper()

        for fill in order.get("fills", []):
            fill_no += 1
            raw = json.dumps(fill, ensure_ascii=False)

            try:
                dt = datetime.fromisoformat(fill["executed_at"].replace("Z", "+00:00"))
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                dt = dt.astimezone(timezone.utc)
            except (KeyError, ValueError):
                anomalies.append(Anomaly(source_file, fill_no, "bad_date", raw))
                continue

            if not symbol:
                anomalies.append(Anomaly(source_file, fill_no, "missing_ticker", raw))
                continue

            if order_side is None:
                anomalies.append(Anomaly(source_file, fill_no, "bad_side", raw))
                continue

            qty_s = fill.get("quantity")
            qty = None
            if qty_s is not None:
                try:
                    qty = float(str(qty_s).strip())
                except ValueError:
                    qty = None
            if qty is None:
                anomalies.append(Anomaly(source_file, fill_no, "unparseable_number", raw))
                continue
            if qty <= 0:
                anomalies.append(Anomaly(source_file, fill_no, "non_positive_quantity", raw))
                continue

            price = fill.get("price")
            if not isinstance(price, (int, float)):
                anomalies.append(Anomaly(source_file, fill_no, "unparseable_number", raw))
                continue
            if price <= 0:
                anomalies.append(Anomaly(source_file, fill_no, "non_positive_price", raw))
                continue

            if currency not in KNOWN_CURRENCIES:
                anomalies.append(Anomaly(source_file, fill_no, "unknown_currency", raw))
                continue

            fee = fill.get("fee", 0.0)
            if fee is None:
                fee = 0.0
            if not isinstance(fee, (int, float)):
                anomalies.append(Anomaly(source_file, fill_no, "unparseable_number", raw))
                continue

            trades.append(Trade(
                broker="C",
                source_row=fill_no,
                source_file=source_file,
                executed_at_utc=dt,
                ticker=symbol,
                side=order_side,
                quantity=qty,
                price=float(price),
                currency=currency,
                fee=float(fee),
                raw=raw,
            ))

    return trades, anomalies
