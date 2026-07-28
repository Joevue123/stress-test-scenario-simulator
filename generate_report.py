#!/usr/bin/env python3
"""CLI entrypoint: replays historical crash scenarios (plus any custom
shock you supply) against the account's current open positions.

    python generate_report.py
    python generate_report.py --account-equity 30000
    python generate_report.py --custom-shock "SPY:-0.20,TSLA:-0.45"
    python generate_report.py --csv out

Meant to run on demand -- not a service. Read-only against the live
account (positions only); never submits an order.
"""
import argparse
import os

import pandas as pd
from dotenv import load_dotenv

load_dotenv()

import positions_source
import scenarios as scenario_defs
import stress_test

ACCOUNT_SIZE = float(os.getenv("ACCOUNT_SIZE", "25000"))


def _build_trading_client():
    from alpaca.trading.client import TradingClient

    return TradingClient(os.environ["APCA_API_KEY_ID"], os.environ["APCA_API_SECRET_KEY"], paper=True)


def _get_positions() -> list[dict]:
    """Swappable seam -- tests monkeypatch this function directly instead
    of requiring a live Alpaca connection, same role Project #34's
    `app._get_positions` plays.
    """
    return positions_source.fetch_positions(_build_trading_client())


def _parse_custom_shock(raw: str) -> dict:
    """'SPY:-0.20,TSLA:-0.45' -> {"SPY": -0.20, "TSLA": -0.45}"""
    shocks = {}
    for pair in raw.split(","):
        symbol, value = pair.split(":")
        shocks[symbol.strip().upper()] = float(value)
    return shocks


def generate(account_equity: float = ACCOUNT_SIZE, custom_shock: str | None = None) -> dict:
    positions = _get_positions()
    scenarios = dict(scenario_defs.SCENARIOS)

    if custom_shock:
        shocks = _parse_custom_shock(custom_shock)
        scenarios["custom"] = {
            "label": f"Custom shock ({custom_shock})",
            "shocks": shocks,
            "default_shock": 0.0,
        }

    return stress_test.run_all_scenarios(positions, scenarios, account_equity)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--account-equity", type=float, default=ACCOUNT_SIZE)
    parser.add_argument("--custom-shock", help='e.g. "SPY:-0.20,TSLA:-0.45" -- tickers not listed get 0%% shock')
    parser.add_argument("--csv", help="directory to write each scenario's position breakdown to as CSV")
    args = parser.parse_args()

    report = generate(args.account_equity, args.custom_shock)

    print("=== Stress Test & Scenario Simulator ===")
    for name, result in report["scenarios"].items():
        marker = " <- WORST" if name == report["worst_scenario"] else ""
        print(f"\n-- {result['label']}{marker} --")
        print(f"Hypothetical P&L: ${result['total_hypothetical_pnl_usd']:+,.2f} "
              f"({result['pct_of_equity']:+.1f}% of equity)")
        for b in result["breakdown"]:
            src_note = "" if b["shock_source"] == "explicit" else " (default shock)"
            print(f"  {b['symbol']:<6} shock={b['shock_pct']:+.1f}%{src_note}  "
                  f"hypothetical P&L=${b['hypothetical_pnl_usd']:+,.2f}")

    if args.csv:
        os.makedirs(args.csv, exist_ok=True)
        for name, result in report["scenarios"].items():
            if not result["breakdown"]:
                continue
            path = os.path.join(args.csv, f"{name}.csv")
            pd.DataFrame(result["breakdown"]).to_csv(path, index=False)
        print(f"\nSaved per-scenario breakdowns to {args.csv}/")


if __name__ == "__main__":
    main()
