"""generate_report._get_positions is monkeypatched to a canned position
list instead of a live Alpaca connection, same swappable-seam pattern
Project #34's test_app.py uses for app._get_positions.
"""
import os
import sys

import pytest

import generate_report as gr


def test_generate_runs_both_builtin_scenarios(monkeypatch):
    monkeypatch.setattr(gr, "_get_positions", lambda: [{"symbol": "SPY", "market_value": 10000.0}])

    report = gr.generate(account_equity=30000.0)

    assert "covid_crash_2020" in report["scenarios"]
    assert "rate_shock_2022" in report["scenarios"]
    assert report["worst_scenario"] is not None


def test_generate_with_custom_shock_adds_a_third_scenario(monkeypatch):
    monkeypatch.setattr(gr, "_get_positions", lambda: [{"symbol": "TSLA", "market_value": 5000.0}])

    report = gr.generate(account_equity=30000.0, custom_shock="TSLA:-0.45")

    assert "custom" in report["scenarios"]
    assert report["scenarios"]["custom"]["total_hypothetical_pnl_usd"] == pytest.approx(-2250.0)


def test_parse_custom_shock():
    assert gr._parse_custom_shock("SPY:-0.20,TSLA:-0.45") == {"SPY": -0.20, "TSLA": -0.45}


def test_main_prints_report_with_worst_marker(monkeypatch, capsys):
    monkeypatch.setattr(gr, "_get_positions", lambda: [{"symbol": "SPY", "market_value": 10000.0}])
    monkeypatch.setattr(sys, "argv", ["generate_report.py"])

    gr.main()

    out = capsys.readouterr().out
    assert "Stress Test & Scenario Simulator" in out
    assert "WORST" in out
    assert "Hypothetical P&L" in out


def test_main_with_no_positions(monkeypatch, capsys):
    monkeypatch.setattr(gr, "_get_positions", lambda: [])
    monkeypatch.setattr(sys, "argv", ["generate_report.py"])

    gr.main()

    out = capsys.readouterr().out
    assert "$+0.00" in out or "$0.00" in out


def test_main_writes_scenario_csvs(monkeypatch, tmp_path):
    monkeypatch.setattr(gr, "_get_positions", lambda: [{"symbol": "SPY", "market_value": 10000.0}])
    csv_dir = str(tmp_path / "out")
    monkeypatch.setattr(sys, "argv", ["generate_report.py", "--csv", csv_dir])

    gr.main()

    assert os.path.exists(os.path.join(csv_dir, "covid_crash_2020.csv"))
    assert os.path.exists(os.path.join(csv_dir, "rate_shock_2022.csv"))
