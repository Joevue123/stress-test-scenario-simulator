# Stress-Test & Scenario Simulator

A backtest over normal market conditions says nothing about how the current
portfolio would actually survive a genuine tail event — a strategy that looks
great in a calm two-year backtest can still get wiped out by a single bad week it
never lived through. This replays two well-documented historical crashes (and any
custom shock you supply) against the account's *current* open positions to
estimate hypothetical loss right now, not against some historical snapshot.

Reads live positions from the same Alpaca paper account
[risk-pre-trade-checker](https://github.com/Joevue123/risk-pre-trade-checker)
(Project #29) protects — this repo never submits an order, only reads
`get_all_positions()`.

**Not in scope:** true per-ticker historical shocks. The two built-in scenarios use
curated, approximate peak-to-trough percentage returns for four broad-market ETFs
(SPY/QQQ/IWM/DIA) during each crash period — real, well-documented figures, but a
static reference table, not a live pull from Project #01's `bars` table. A ticker
outside that table falls back to a flat `default_shock` (the broad market's own
move), which is a reasonable proxy, not a real per-ticker beta adjustment. Pulling
each specific ticker's actual historical return over each crash window from the
`bars` table is a natural, more precise follow-on — this project's tech list
(Python/Pandas, no PostgreSQL) deliberately doesn't attempt it.

## Setup

```bash
cp .env.example .env   # fill in APCA_API_KEY_ID, APCA_API_SECRET_KEY
pip install -r requirements-dev.txt
```

## Usage

```bash
docker build -t stress-test-scenario-simulator .

docker run --rm --env-file .env stress-test-scenario-simulator
docker run --rm --env-file .env stress-test-scenario-simulator --account-equity 30000
docker run --rm --env-file .env stress-test-scenario-simulator --custom-shock "TSLA:-0.45"
docker run --rm --env-file .env stress-test-scenario-simulator --csv out
```

```
=== Stress Test & Scenario Simulator ===

-- COVID Crash (2020-02-19 to 2020-03-23) <- WORST --
Hypothetical P&L: $-3,390.00 (-11.3% of equity)
  SPY    shock=-33.9%  hypothetical P&L=$-3,390.00

-- 2022 Rate Shock (2022-01-03 to 2022-10-12) --
Hypothetical P&L: $-2,540.00 (-8.5% of equity)
  SPY    shock=-25.4%  hypothetical P&L=$-2,540.00
```

`--custom-shock` adds a third, ad-hoc scenario (`"TICKER:-0.XX,TICKER2:-0.YY"`) run
alongside the two built-in ones — tickers not named in it get a 0% shock, not the
scenario's own default. `--csv <dir>` writes each scenario's full position
breakdown out as its own CSV.

## How it works

1. **`positions_source.py`** — maps a live Alpaca `TradingClient.get_all_positions()`
   result into plain `{"symbol", "qty", "market_value"}` dicts. No `alpaca-py`
   import here — a real position object already exposes those as plain
   attributes, same duck-typed boundary `risk-pre-trade-checker`'s
   `risk_check.check()` uses for the identical call.
2. **`scenarios.py`** — the two curated historical scenarios (see "Not in scope").
3. **`stress_test.py`** — pure logic, no I/O: `apply_scenario` shocks each position's
   market value by its ticker's scenario shock (or the scenario's `default_shock`),
   sign-aware for shorts (a negative `market_value` times a negative shock is a
   *gain* — a short position benefits from a crash). `run_all_scenarios` runs every
   named scenario against the same position snapshot and flags the worst
   (largest-magnitude loss) one.
4. **`generate_report.py`** — CLI: fetches live positions, runs the built-in
   scenarios plus any `--custom-shock`, prints the report, and optionally writes
   each scenario's breakdown to CSV via pandas.

## Tests

```bash
pytest tests/ -v
```

- `test_scenarios.py` — sanity-checks the static scenario data itself: every
  scenario has a label/shocks/default_shock, and every shock is a loss (this is a
  crash-scenario table, not a rally one).
- `test_stress_test.py` — pure logic: explicit vs. default-shock fallback, the
  short-position sign flip, empty positions, worst-first breakdown ordering,
  `pct_of_equity`, worst-scenario selection, and the zero-equity
  divide-by-zero guard.
- `test_positions_source.py` — mapping against a fake Alpaca client/position (same
  `_FakeClient`/`_FakePosition` shape used throughout this portfolio), including
  the string-valued fields real Alpaca responses return.
- `test_generate_report.py` — full flow with `generate_report._get_positions`
  monkeypatched to canned position lists: both built-in scenarios running,
  `--custom-shock` adding a third, the worst-scenario marker printing, the
  no-positions case, and CSV output.

## Notes

- A scenario's `shocks` dict only ever needs updating when a new crash period gets
  added — the four ETF tickers already covering SPY/QQQ/IWM/DIA are meant to proxy
  the broad market for any name not explicitly listed via `default_shock`, not to
  be exhaustive.
- `--custom-shock` scenarios use a `default_shock` of `0.0`, not the built-in
  scenarios' loss default — an ad-hoc "what if AAPL drops 20%" check shouldn't
  silently also shock every other position you happen to be holding.
