import argparse
import os
from datetime import timedelta
from pathlib import Path

from .models import Anomaly
from .parsers import parse_broker_a, parse_broker_b, parse_broker_c
from .fx import load_or_fetch_rates, enrich_fx
from .pnl import compute_pnl
from .writer import write_ledger, write_pnl, write_anomalies


def dedupe(trades):
    kept, anomalies = [], []
    for t in sorted(trades, key=lambda x: (x.broker, x.source_row)):
        is_dup = False
        for k in kept:
            if (k.broker == t.broker
                    and k.ticker == t.ticker
                    and k.side == t.side
                    and k.quantity == t.quantity
                    and k.price == t.price
                    and abs((k.executed_at_utc - t.executed_at_utc).total_seconds()) <= 1.0):
                is_dup = True
                break
        if is_dup:
            anomalies.append(Anomaly(t.source_file, t.source_row, "duplicate", t.raw))
        else:
            kept.append(t)
    return kept, anomalies


def run(input_dir, out_dir, fx_cache):
    input_path = Path(input_dir)
    for name in ("broker_a.csv", "broker_b.csv", "broker_c.json"):
        if not (input_path / name).exists():
            raise SystemExit(f"Missing input file: {input_path / name}")

    all_trades, all_anomalies = [], []
    for name, parser in (
        ("broker_a.csv", parse_broker_a),
        ("broker_b.csv", parse_broker_b),
        ("broker_c.json", parse_broker_c),
    ):
        trades, anomalies = parser(str(input_path / name))
        all_trades.extend(trades)
        all_anomalies.extend(anomalies)

    kept, dup_anomalies = dedupe(all_trades)
    all_anomalies.extend(dup_anomalies)

    currencies = {t.currency for t in kept if t.currency != "USD"}
    if currencies:
        min_d = min(t.executed_at_utc.date() for t in kept)
        max_d = max(t.executed_at_utc.date() for t in kept)
        start = (min_d - timedelta(days=10)).isoformat()
        end = (max_d + timedelta(days=1)).isoformat()
        rates = load_or_fetch_rates(start, end, currencies, fx_cache)
    else:
        rates = {}
    enrich_fx(kept, rates)

    kept.sort(key=lambda t: (t.executed_at_utc, t.trade_id))

    pnl_rows, pnl_anomalies = compute_pnl(kept)
    all_anomalies.extend(pnl_anomalies)

    os.makedirs(out_dir, exist_ok=True)
    write_ledger(os.path.join(out_dir, "ledger.csv"), kept)
    write_pnl(os.path.join(out_dir, "pnl.csv"), pnl_rows)
    write_anomalies(os.path.join(out_dir, "anomalies.csv"), all_anomalies)


def main():
    p = argparse.ArgumentParser(prog="ledger")
    p.add_argument("--input", required=True, help="Input data directory")
    p.add_argument("--out", required=True, help="Output directory")
    p.add_argument("--fx-cache", default=".fx_cache.json", help="FX cache file")
    args = p.parse_args()
    run(args.input, args.out, args.fx_cache)


if __name__ == "__main__":
    main()
