import pytest

import stress_test as st

SCENARIO = {
    "label": "Test Crash",
    "shocks": {"SPY": -0.30, "QQQ": -0.40},
    "default_shock": -0.20,
}


def test_apply_scenario_explicit_shock():
    positions = [{"symbol": "SPY", "market_value": 10000.0}]
    result = st.apply_scenario(positions, SCENARIO)

    assert result["total_hypothetical_pnl_usd"] == pytest.approx(-3000.0)
    assert result["breakdown"][0]["shock_source"] == "explicit"
    assert result["breakdown"][0]["shock_pct"] == pytest.approx(-30.0)


def test_apply_scenario_falls_back_to_default_shock():
    positions = [{"symbol": "AAPL", "market_value": 5000.0}]
    result = st.apply_scenario(positions, SCENARIO)

    assert result["breakdown"][0]["shock_source"] == "default"
    assert result["total_hypothetical_pnl_usd"] == pytest.approx(-1000.0)


def test_apply_scenario_short_position_gains_during_crash():
    # short SPY (negative market_value): a -30% shock on a negative
    # market_value is a positive hypothetical P&L -- a short gains in a crash.
    positions = [{"symbol": "SPY", "market_value": -10000.0}]
    result = st.apply_scenario(positions, SCENARIO)

    assert result["total_hypothetical_pnl_usd"] == pytest.approx(3000.0)


def test_apply_scenario_empty_positions():
    result = st.apply_scenario([], SCENARIO)
    assert result["total_hypothetical_pnl_usd"] == 0.0
    assert result["breakdown"] == []


def test_apply_scenario_breakdown_sorted_worst_first():
    positions = [
        {"symbol": "QQQ", "market_value": 1000.0},   # -400
        {"symbol": "SPY", "market_value": 10000.0},  # -3000
    ]
    result = st.apply_scenario(positions, SCENARIO)
    assert [b["symbol"] for b in result["breakdown"]] == ["SPY", "QQQ"]


def test_run_all_scenarios_computes_pct_of_equity():
    positions = [{"symbol": "SPY", "market_value": 10000.0}]
    scenarios = {"test": SCENARIO}

    report = st.run_all_scenarios(positions, scenarios, account_equity=30000.0)

    assert report["scenarios"]["test"]["pct_of_equity"] == pytest.approx(-3000.0 / 30000.0 * 100)


def test_run_all_scenarios_identifies_worst_scenario():
    mild = {"label": "Mild", "shocks": {"SPY": -0.05}, "default_shock": -0.05}
    severe = {"label": "Severe", "shocks": {"SPY": -0.50}, "default_shock": -0.50}
    positions = [{"symbol": "SPY", "market_value": 10000.0}]

    report = st.run_all_scenarios(positions, {"mild": mild, "severe": severe}, account_equity=30000.0)

    assert report["worst_scenario"] == "severe"


def test_run_all_scenarios_zero_equity_avoids_division_by_zero():
    positions = [{"symbol": "SPY", "market_value": 10000.0}]
    report = st.run_all_scenarios(positions, {"test": SCENARIO}, account_equity=0.0)
    assert report["scenarios"]["test"]["pct_of_equity"] == 0.0


def test_run_all_scenarios_empty_scenarios_has_no_worst():
    report = st.run_all_scenarios([], {}, account_equity=30000.0)
    assert report["worst_scenario"] is None
    assert report["scenarios"] == {}
