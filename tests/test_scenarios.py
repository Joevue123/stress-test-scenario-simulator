import scenarios


def test_every_scenario_is_well_formed():
    for name, scenario in scenarios.SCENARIOS.items():
        assert "label" in scenario
        assert isinstance(scenario["shocks"], dict)
        assert "default_shock" in scenario
        assert scenario["default_shock"] < 0, f"{name}'s default_shock should be a loss"
        for ticker, shock in scenario["shocks"].items():
            assert isinstance(ticker, str)
            assert shock < 0, f"{name}'s shock for {ticker} should be negative (a crash scenario)"


def test_covid_and_rate_shock_scenarios_present():
    assert "covid_crash_2020" in scenarios.SCENARIOS
    assert "rate_shock_2022" in scenarios.SCENARIOS
