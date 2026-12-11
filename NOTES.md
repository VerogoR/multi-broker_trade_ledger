# Notes

## Assumptions the data forced

- **Fee = 0 only when the cell is empty.** A row must still carry the full
  column count (6 for A, 7 for B; `fee` key optional in C). A row with a
  missing fee column becomes `unparseable_number`, because field boundaries
  are ambiguous once a column is absent.
- **"within 1 s"** = `|Δt| ≤ 1.0 s`. Verified on broker_c: fills 6 (`:02`)
  and 9 (`:03`) are exactly 1 s apart and the later is logged as duplicate.
- **Duplicate key** is `(broker, ticker, side, quantity, price)` with exact
  float equality, plus the 1 s window, scoped to the same broker. Cross-
  broker duplicates are not collapsed — spec lists broker as part of the key.
- **Ticker normalisation**: upper-case, strip whitespace, drop everything
  after the last `.` (`AAPL.US` → `AAPL`, ` sap.de ` → `SAP`). broker_a
  tickers pass through unchanged.
- **broker_b numbers**: decimal comma; regular and non-breaking spaces are
  thousands separators. Dot-as-thousands (`1.179,46`) is not handled — no
  such row in the sample.
- **Validation order** per row: date → ticker → side → quantity → price →
  currency → fee; first failure wins and the row is dropped. Confirmed on
  broker_b row 15 (`-5` → `non_positive_price`, not `unparseable_number`).
- **Blank CSV lines** are skipped but counted in `source_row` (header = 1).
  Verified in broker_a: rows 36–37 are blank, so `A-35` jumps to `A-38`.
  Blank lines are not logged — no reason code for them.
- **broker_c `source_row`** is the fill counter across the whole document
  (1, 2, 3, …). Dropped and duplicate fills still advance the counter, so
  `source_row` has gaps by design (e.g. rows 6, 7, 9, 10, 11 survive the
  AZN order; 8 and 9 are duplicates but 11 is a distinct qty).
- **broker_c side is order-level**, not fill-level. `hold` on order C-1012
  logs every fill in the order as `bad_side` (row 24).
- **Deduplication runs before FX**, on original-currency values, because
  the spec lists the duplicate key in trade fields, not in USD.
- **Sorting** is `(executed_at_utc, trade_id)` with plain string order on
  `trade_id`, so `A-10` sorts before `A-9` when times are equal.
- **FX**: one range request to `api.frankfurter.dev` covering
  `[min_date − 10 days, max_date + 1 day]`, cached in `.fx_cache.json`.
  Frankfurter returns `1 USD = r CCY`; we invert to `fx_rate = 1/r` (USD
  per unit of currency). Non-business days resolve to the latest earlier
  date via `bisect_right` — verified on Easter Monday 2026-04-06 → 2026-04-02
  and Saturday 2026-04-11 → 2026-04-10.
- **Rounding only on write**: `fx_rate` 6 dp, `price_usd` / `fee_usd` 4 dp,
  P&L columns 2 dp. All arithmetic runs at full float precision.
- **`price`, `quantity`, `fee` in `ledger.csv`** are written with the
  minimum number of digits (no trailing zeros: `1` not `1.00`, `148` not
  `148.00`). Only `*_usd` and `fx_rate` get fixed precision.
- **P&L fees**: `realized_pnl_usd` subtracts the sum of `fee_usd` for every
  ledger trade of the ticker, including fees on still-open lots, per spec.
- **`open_quantity = quantity_bought − matched_sold`**, not
  `quantity_bought − quantity_sold`. On `sell_exceeds_holdings` the row
  stays in the ledger, only the unmatched part is excluded from P&L, and
  `open_quantity` never goes negative (TSLA fill 13: 50 sold, 30 matched,
  open = 25 across the whole ticker).
- **`raw` column** in `anomalies.csv`: for CSV inputs it is the original
  line verbatim (no trailing newline); for JSON it is
  `json.dumps(fill, ensure_ascii=False)` preserving key order.
- **Encoding**: all inputs read as `utf-8-sig`; broker_a.csv ships with a
  BOM in the sample and is handled.
- **`.fx_cache.json` is committed.** The sample data is dated 2026 and
  frankfurter will not have those rates until then, so a fresh clone must
  reuse the cache for `output/` to be reproducible.

## What I'd do next

- Integration test that runs the full pipeline on `data/` and snapshots
  `output/`, so any change in parsing, FX, or FIFO is caught immediately.
- Handle dot-thousands in EU numbers (`1.179,46`) and quoted CSV fields
  via the `csv` module. Today a quoted comma inside a field would split
  the row.
- Tolerant column parsing: accept rows with a missing fee column as
  `fee = 0`. Rejected for now because field boundaries become ambiguous
  for extra columns.
- `--dup-window` flag, since 1 s is a guess about how each broker
  timestamps its export.
- FX cache with per-currency invalidation instead of the current
  all-or-nothing blob.
- `--offline` flag that fails fast if the cache does not cover the range,
  instead of attempting a network call.

## Time spent

About 3 hours: three parsers, FX client with cache, dedupe, FIFO P&L with
fee accounting, writers with per-column rounding, parsing and pnl tests,
README and these notes.
