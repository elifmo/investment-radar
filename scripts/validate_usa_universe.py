#!/usr/bin/env python3
"""
Check the USA scan universe after a refresh.

Usage:
  python3 scripts/validate_usa_universe.py              # structure + changes vs previous snapshots
  python3 scripts/validate_usa_universe.py --market-data  # also checks Yahoo price coverage

Exits 1 if a structural check fails. Coverage problems are printed as warnings.
"""

from __future__ import annotations

import argparse
import logging
import sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))

from sp500_universe import normalize_ticker
from universe_snapshots import HISTORY_DIR
from usa_universe import load_nasdaq100_universe, load_usa_scan_universe, load_watchlist_extras

MIN_DAILY_BARS = 60    # the daily scorer and entry gate need at least this many bars
FULL_YEAR_BARS = 252   # 52-week-high check needs a full year


def _snapshots(name: str) -> list[Path]:
    return sorted(HISTORY_DIR.glob(f"{name}_*.yaml"))


def _tickers(path: Path, key: str) -> set[str]:
    raw = yaml.safe_load(path.read_text()) or {}
    return {normalize_ticker(e["ticker"]) for e in raw.get(key) or [] if e.get("ticker")}


def structure() -> tuple[list[str], list[dict]]:
    errors: list[str] = []
    entries = load_usa_scan_universe("sp500_nasdaq")
    tickers = [e["ticker"] for e in entries]

    dupes = [t for t, n in Counter(tickers).items() if n > 1]
    if dupes:
        errors.append(f"Duplicate tickers: {dupes}")
    missing_src = [e["ticker"] for e in entries if not e.get("sources")]
    if missing_src:
        errors.append(f"Entries without a source: {missing_src}")

    universe = set(tickers)
    for label, group in [("Nasdaq-100", load_nasdaq100_universe()), ("watchlist", load_watchlist_extras())]:
        lost = sorted({e["ticker"] for e in group} - universe)
        if lost:
            errors.append(f"{label} tickers missing from the universe: {lost}")

    for name in ("sp500", "nasdaq100"):
        raw = yaml.safe_load((ROOT / "config" / f"{name}.yaml").read_text()) or {}
        for field in ("source", "updated_at"):
            if not raw.get(field):
                errors.append(f"config/{name}.yaml has no {field}")
        if raw.get("count") != len(raw.get(name) or []):
            errors.append(f"config/{name}.yaml count {raw.get('count')} != {len(raw.get(name) or [])} entries")
        if raw.get("updated_at") and not (HISTORY_DIR / f"{name}_{raw['updated_at']}.yaml").exists():
            errors.append(f"No snapshot for config/{name}.yaml dated {raw['updated_at']}")

    print(f"Unique tickers: {len(universe)}")
    first = Counter(e["sources"][0] for e in entries if e.get("sources"))
    print(f"  first source — S&P 500: {first['sp500']}, Nasdaq-100 only: {first['nasdaq100']}, "
          f"watchlist only: {first['watchlist']}")
    print("  source combinations:")
    for combo, n in Counter(tuple(e.get("sources", [])) for e in entries).most_common():
        print(f"    {' + '.join(combo):35s} {n}")
    unknown = sorted(e["ticker"] for e in entries if e["sector"] == "Unknown")
    if unknown:
        print(f"  WARNING sector Unknown ({len(unknown)}): {', '.join(unknown)}")

    for name, key in (("sp500", "sp500"), ("nasdaq100", "nasdaq100")):
        snaps = _snapshots(name)
        if len(snaps) >= 2:
            prev, cur = _tickers(snaps[-2], key), _tickers(snaps[-1], key)
            print(f"  {name}: {snaps[-2].stem} → {snaps[-1].stem}: "
                  f"added {sorted(cur - prev)}, removed {sorted(prev - cur)}")
    return errors, entries


def market_data(tickers: list[str]) -> None:
    import yfinance as yf

    logging.getLogger("yfinance").setLevel(logging.CRITICAL)
    short, dead, partial = [], [], []
    for t in tickers:
        hist = yf.Ticker(t).history(period="2y", auto_adjust=False)
        n = len(hist.dropna(subset=["Close"]))
        if n == 0:
            dead.append(t)
        elif n < MIN_DAILY_BARS:
            short.append(f"{t} ({n})")
        elif n < FULL_YEAR_BARS:
            partial.append(f"{t} ({n})")
    if dead:
        print(f"  WARNING no price data (check status before removing): {', '.join(dead)}")
    if short:
        print(f"  WARNING fewer than {MIN_DAILY_BARS} daily bars — cannot be scored yet: {', '.join(short)}")
    if partial:
        print(f"  NOTE under one year of history — 52-week checks limited: {', '.join(partial)}")
    if not (dead or short or partial):
        print("  Market data: every ticker has at least a year of daily history")


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate the USA scan universe")
    parser.add_argument("--market-data", action="store_true", help="Check Yahoo price coverage (slow)")
    args = parser.parse_args()
    logging.disable(logging.INFO)

    errors, entries = structure()
    if args.market_data:
        market_data([e["ticker"] for e in entries])
    if errors:
        print("FAILED:")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)
    print("OK")


if __name__ == "__main__":
    main()
