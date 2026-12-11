import bisect
import json
import os
import urllib.request


def _fetch_rates(start: str, end: str, currencies: set) -> dict:
    symbols = ",".join(sorted(c for c in currencies if c != "USD"))
    if not symbols:
        return {}
    url = f"https://api.frankfurter.dev/v1/{start}..{end}?base=USD&symbols={symbols}"
    req = urllib.request.Request(url, headers={"User-Agent": "ledger-cli/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)

    result: dict = {}
    for d, day_rates in data.get("rates", {}).items():
        for c, r in day_rates.items():
            result.setdefault(c, {})[d] = 1.0 / r
    return result


def load_or_fetch_rates(start: str, end: str, currencies: set, cache_path: str) -> dict:
    if os.path.exists(cache_path):
        try:
            with open(cache_path) as f:
                cache = json.load(f)
        except (json.JSONDecodeError, OSError):
            cache = {}
        if (cache.get("start") and cache.get("end")
                and cache["start"] <= start and cache["end"] >= end
                and all(c in cache.get("rates", {}) for c in currencies)):
            return cache["rates"]

    rates = _fetch_rates(start, end, currencies)
    cache = {"start": start, "end": end, "rates": rates}
    with open(cache_path, "w") as f:
        json.dump(cache, f)
    return rates


def get_rate(currency: str, date_str: str, rates: dict) -> tuple:
    dates = sorted(rates[currency].keys())
    idx = bisect.bisect_right(dates, date_str) - 1
    if idx < 0:
        raise ValueError(f"No FX rate for {currency} on or before {date_str}")
    d = dates[idx]
    return rates[currency][d], d


def enrich_fx(trades, rates):
    for t in trades:
        date_str = t.executed_at_utc.strftime("%Y-%m-%d")
        if t.currency == "USD":
            t.fx_rate = 1.0
            t.fx_date = date_str
        else:
            r, d = get_rate(t.currency, date_str, rates)
            t.fx_rate = r
            t.fx_date = d
        t.price_usd = t.price * t.fx_rate
        t.fee_usd = t.fee * t.fx_rate
