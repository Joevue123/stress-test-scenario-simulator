"""Curated historical crash scenarios: approximate peak-to-trough
percentage returns for major broad-market ETFs during two well-documented
tail events. These are static reference figures, not backtested or pulled
live -- this project's tech list is Python/Pandas/NumPy only, no live data
pull (see db.py's absence and the README's "Not in scope"). A ticker not
explicitly listed in a scenario's `shocks` falls back to `default_shock`,
a flat proxy for "apply the broad market's move," not a real per-ticker
beta adjustment.
"""
from __future__ import annotations

SCENARIOS = {
    "covid_crash_2020": {
        "label": "COVID Crash (2020-02-19 to 2020-03-23)",
        "shocks": {
            "SPY": -0.339,  # S&P 500
            "QQQ": -0.281,  # Nasdaq-100
            "IWM": -0.418,  # Russell 2000 -- small caps hit hardest
            "DIA": -0.373,  # Dow Jones
        },
        "default_shock": -0.339,
    },
    "rate_shock_2022": {
        "label": "2022 Rate Shock (2022-01-03 to 2022-10-12)",
        "shocks": {
            "SPY": -0.254,
            "QQQ": -0.344,  # rate-sensitive tech hit hardest
            "IWM": -0.256,
            "DIA": -0.213,
        },
        "default_shock": -0.254,
    },
}
