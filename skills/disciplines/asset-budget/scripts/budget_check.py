#!/usr/bin/env python3
"""Check a generated-asset batch against a spend ceiling.

Reads a budget file, sums the quoted ceilings, and reports whether the batch fits
the ceiling and the balance. Works offline so it can gate a batch before any call
is made.

Exit codes:
  0  the batch fits
  1  the batch crosses the ceiling or the balance
  2  the budget file is missing or malformed
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def load(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        sys.exit(f"error: no budget file at {path}; copy assets/budget.json first")
    except json.JSONDecodeError as exc:
        sys.exit(f"error: {path} is not valid JSON ({exc}); fix it before spending")
    if not isinstance(data, dict):
        sys.exit(f"error: {path} must hold a JSON object")
    return data


def money(value: float) -> str:
    return f"${value:.4f}"


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="budget_check.py",
        description="Check a generated-asset batch against its spend ceiling.",
        epilog=(
            "The ceiling bounds the whole batch. A quote bounds one call, so every "
            "item is summed here before anything is generated."
        ),
    )
    parser.add_argument("budget", type=Path, help="path to the budget JSON file")
    parser.add_argument(
        "--quote",
        action="store_true",
        help="check the planned items before any call is made",
    )
    parser.add_argument(
        "--reconcile",
        action="store_true",
        help="compare what the log says was charged with the quotes",
    )
    args = parser.parse_args()

    data = load(args.budget)
    ceiling = float(data.get("ceiling_usd", 0) or 0)
    balance = float(data.get("balance_usd", 0) or 0)
    items = data.get("items") or []
    log = data.get("log") or []

    if args.reconcile:
        charged = sum(float(row.get("charged_usd", 0) or 0) for row in log)
        quoted = sum(float(row.get("quote_usd", 0) or 0) for row in log)
        print(f"logged calls: {len(log)}")
        print(f"quoted total: {money(quoted)}")
        print(f"charged total: {money(charged)}")
        if charged > quoted + 1e-9:
            print(f"OVER QUOTE by {money(charged - quoted)}; stop the batch and report it")
            return 1
        if charged > ceiling + 1e-9:
            print(f"OVER CEILING by {money(charged - ceiling)}")
            return 1
        print(f"within ceiling, {money(ceiling - charged)} left")
        return 0

    pending = [row for row in items if row.get("state") != "done"]
    planned = sum(float(row.get("max_cost_usd", row.get("quote_usd", 0)) or 0) for row in pending)
    print(f"pending items: {len(pending)}")
    print(f"planned worst case: {money(planned)}")

    over = False
    if planned > ceiling + 1e-9:
        print(f"OVER CEILING {money(ceiling)} by {money(planned - ceiling)}; drop or downgrade items")
        over = True
    if planned > balance + 1e-9:
        print(f"OVER BALANCE {money(balance)} by {money(planned - balance)}; top up or shorten the batch")
        over = True

    running = 0.0
    for row in pending:
        cost = float(row.get("max_cost_usd", row.get("quote_usd", 0)) or 0)
        running += cost
        if running > ceiling + 1e-9:
            print(f"crosses the ceiling at {row.get('item', '?')} after {money(running - cost)}")
            break

    if over:
        return 1
    print(f"fits, {money(ceiling - planned)} of the ceiling unused")
    return 0


if __name__ == "__main__":
    sys.exit(main())
