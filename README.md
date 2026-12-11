# multi-broker_ledger

Merge broker exports into one USD ledger with FIFO P&L.

## Run (Python 3.11+)
    python -m ledger --input data/ --out output/

## Test
    python -m venv .venv && . .venv/bin/activate && pip install pytest
    pytest
