"""Pure logic: applies a scenario's ticker-level shocks to a snapshot of
open positions to estimate hypothetical loss. No network/DB.
"""
from __future__ import annotations


def apply_scenario(positions: list[dict], scenario: dict) -> dict:
    """positions: [{"symbol", "market_value", ...}, ...] -- market_value
    can be negative for a short position, in which case the hypothetical
    P&L moves opposite the shock (a scenario's -30% shock is a gain on a
    short, same sign convention as Project #29's absolute-notional
    exposure check applied in reverse here).
    """
    shocks = scenario["shocks"]
    default_shock = scenario["default_shock"]

    breakdown = []
    for p in positions:
        shock = shocks.get(p["symbol"], default_shock)
        hypothetical_pnl_usd = p["market_value"] * shock
        breakdown.append({
            "symbol": p["symbol"],
            "market_value_usd": p["market_value"],
            "shock_pct": shock * 100,
            "hypothetical_pnl_usd": hypothetical_pnl_usd,
            "shock_source": "explicit" if p["symbol"] in shocks else "default",
        })

    breakdown.sort(key=lambda b: b["hypothetical_pnl_usd"])  # worst (most negative) first

    return {
        "label": scenario["label"],
        "breakdown": breakdown,
        "total_hypothetical_pnl_usd": sum(b["hypothetical_pnl_usd"] for b in breakdown),
    }


def run_all_scenarios(positions: list[dict], scenarios: dict, account_equity: float) -> dict:
    """Runs every named scenario against the same position snapshot,
    reports each one's hypothetical loss as a pct of account_equity, and
    flags the worst (largest-magnitude loss) scenario.
    """
    results = {}
    for name, scenario in scenarios.items():
        result = apply_scenario(positions, scenario)
        result["pct_of_equity"] = (
            result["total_hypothetical_pnl_usd"] / account_equity * 100 if account_equity > 0 else 0.0
        )
        results[name] = result

    worst_name = min(results, key=lambda n: results[n]["total_hypothetical_pnl_usd"]) if results else None

    return {"scenarios": results, "worst_scenario": worst_name}
