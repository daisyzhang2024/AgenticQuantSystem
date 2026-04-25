# Testing — pytest Patterns

Pytest patterns for the kind of code this skill produces. The themes: test behavior not implementation, parametrize over copy-paste, mock at trust boundaries, don't test trivial getters.

## Default test structure

Test files live in a `tests/` directory next to the source code, mirroring the source structure:

```
project/
├── myproject/
│   ├── data.py
│   ├── orders.py
│   └── strategy.py
└── tests/
    ├── test_data.py
    ├── test_orders.py
    └── test_strategy.py
```

A test function:

```python
import pytest

from myproject.strategy import annualized_sharpe


def test_annualized_sharpe_zero_for_constant_returns():
    returns = pd.Series([0.001] * 252)
    assert annualized_sharpe(returns) == pytest.approx(float("inf"))  # std is zero


def test_annualized_sharpe_known_value():
    returns = pd.Series([0.001, -0.002, 0.003, -0.001])
    expected = returns.mean() / returns.std() * np.sqrt(252)
    assert annualized_sharpe(returns) == pytest.approx(expected)
```

Test names describe what is being verified. The pattern is `test_<function>_<scenario>_<expected_outcome>` or just `test_<plain_english_assertion>`.

## What to test

Test behavior that matters, not implementation:

- Pure functions with non-trivial logic — return value for various inputs
- Public API of any module — invariants, edge cases, error paths
- Integration boundaries — that the right calls are made to external systems
- Bug fixes — a regression test for every bug you fix
- Anything you got wrong in code review

## What NOT to test

Don't test code that's obviously correct just by reading it:

- Trivial getters/setters (`return self.x`)
- Pure data containers (dataclasses without methods)
- Code that's a thin wrapper over a tested library function
- Implementation details that the test would have to mirror

If the test would just restate the implementation, the test isn't earning its keep.

## Parametrize over copy-paste

When the same test runs against multiple inputs:

```python
@pytest.mark.parametrize(
    "returns, expected_sign",
    [
        (pd.Series([0.01, 0.02, 0.01, 0.015]), "positive"),
        (pd.Series([-0.01, -0.02, -0.01, -0.015]), "negative"),
        (pd.Series([0.0, 0.0, 0.0]), "zero"),
    ],
)
def test_sharpe_sign_matches_returns(returns, expected_sign):
    sharpe = annualized_sharpe(returns)
    if expected_sign == "positive":
        assert sharpe > 0
    elif expected_sign == "negative":
        assert sharpe < 0
    else:
        assert math.isnan(sharpe) or sharpe == 0
```

Use `pytest.param` with `id` for readable test output:

```python
@pytest.mark.parametrize(
    "lookback, expected_signals",
    [
        pytest.param(20, 5, id="short_lookback"),
        pytest.param(60, 3, id="medium_lookback"),
        pytest.param(200, 1, id="long_lookback"),
    ],
)
def test_signal_count_decreases_with_lookback(lookback, expected_signals): ...
```

## Fixtures

Use fixtures for setup that's shared across multiple tests:

```python
@pytest.fixture
def sample_bars() -> pd.DataFrame:
    """Daily bars for one symbol over 252 trading days."""
    dates = pd.bdate_range("2024-01-01", periods=252)
    return pd.DataFrame(
        {
            "open": np.random.uniform(100, 110, 252),
            "high": np.random.uniform(110, 120, 252),
            "low": np.random.uniform(90, 100, 252),
            "close": np.random.uniform(100, 110, 252),
            "volume": np.random.randint(1_000_000, 10_000_000, 252),
        },
        index=dates,
    )


def test_sma_warmup(sample_bars: pd.DataFrame):
    sma = sample_bars["close"].rolling(20).mean()
    assert sma.iloc[:19].isna().all()
    assert sma.iloc[19:].notna().all()
```

Fixture scopes:

- Default (function): re-created for each test
- `scope="module"`: shared across tests in a file
- `scope="session"`: shared across the entire test run

Use `module` or `session` scope for expensive setup (loading large datasets, starting a database).

## Mocking external systems

For code that calls a broker, web API, or database, mock at the boundary:

```python
from unittest.mock import MagicMock


def test_place_order_calls_broker_with_correct_args():
    ib = MagicMock()
    contract = Stock("SPY", "SMART", "USD")

    place_market(ib, contract, qty=100)

    ib.placeOrder.assert_called_once()
    call_args = ib.placeOrder.call_args
    assert call_args[0][0] == contract
    assert call_args[0][1].action == "BUY"
    assert call_args[0][1].totalQuantity == 100
```

For HTTP, use `responses` or `httpx.MockTransport`:

```python
import responses


@responses.activate
def test_fetch_quote():
    responses.add(
        responses.GET,
        "https://api.example.com/quote/SPY",
        json={"price": 580.5, "volume": 12_345_678},
    )

    quote = fetch_quote("SPY")
    assert quote.price == 580.5
```

For database, use an in-memory SQLite or a test container — not a unit-test mock.

## Approximate equality for floats

Never use `==` on floats. Always `pytest.approx`:

```python
assert annualized_sharpe(returns) == pytest.approx(0.82, abs=0.01)
assert position.value == pytest.approx(10_000, rel=0.001)
```

`abs=` for absolute tolerance, `rel=` for relative.

For pandas/numpy:

```python
import numpy as np
import pandas as pd

# numpy
np.testing.assert_allclose(actual, expected, rtol=1e-5)

# pandas
pd.testing.assert_series_equal(actual, expected, check_exact=False)
pd.testing.assert_frame_equal(actual, expected, check_dtype=False)
```

## Testing for exceptions

```python
def test_invalid_currency_raises():
    with pytest.raises(ValueError, match="unknown currency"):
        Stock("SPY", "SMART", "XYZ")


def test_no_exception_when_valid():
    # No assertion needed; absence of exception is the test
    Stock("SPY", "SMART", "USD")
```

The `match=` argument is a regex against `str(exception)` — use it to catch the right exception, not just any exception of that class.

## Test discovery and naming

Pytest discovers tests by:

- File: `test_*.py` or `*_test.py`
- Class: `Test*` (no `__init__`)
- Function/method: `test_*`

Don't fight discovery — name tests so they're auto-discovered.

## conftest.py for shared fixtures

Fixtures defined in `conftest.py` are available to all tests in that directory and subdirectories without import:

```python
# tests/conftest.py
import pytest
import pandas as pd


@pytest.fixture(scope="session")
def historical_bars() -> pd.DataFrame:
    """Pre-loaded SPY daily bars for 2020-2024 — reused across tests."""
    return pd.read_parquet("tests/fixtures/spy_2020_2024.parquet")
```

```python
# tests/test_strategy.py — no import needed
def test_strategy_runs_on_real_data(historical_bars):
    result = run_strategy(historical_bars)
    assert result.total_return > 0
```

## Markers

Mark slow or integration tests so they can be run separately:

```python
@pytest.mark.slow
def test_full_backtest():
    """Full multi-year backtest — runs in ~30s."""
    ...


@pytest.mark.integration
def test_real_broker_connection():
    """Hits a live paper broker — requires network and credentials."""
    ...
```

Run only fast tests during development:

```bash
pytest -m "not slow"
pytest -m "not integration and not slow"
```

Register markers in `pyproject.toml` to avoid warnings:

```toml
[tool.pytest.ini_options]
markers = [
    "slow: marks tests as slow",
    "integration: marks integration tests",
]
```

## What a good test file looks like

A test file is structured like the module under test, grouped by behavior:

```python
"""Tests for myproject.strategy."""

import math

import numpy as np
import pandas as pd
import pytest

from myproject.strategy import annualized_sharpe, rolling_sharpe


# ----- annualized_sharpe -----

def test_annualized_sharpe_constant_returns_is_inf():
    returns = pd.Series([0.001] * 252)
    assert annualized_sharpe(returns) == float("inf")


def test_annualized_sharpe_zero_returns_is_nan():
    returns = pd.Series([0.0] * 252)
    assert math.isnan(annualized_sharpe(returns))


@pytest.mark.parametrize("rf", [0.0, 0.02, 0.05])
def test_annualized_sharpe_decreases_with_higher_rf(rf):
    returns = pd.Series(np.random.normal(0.0005, 0.01, 252))
    sharpe_rf0 = annualized_sharpe(returns, risk_free_rate=0)
    sharpe_rf = annualized_sharpe(returns, risk_free_rate=rf)
    assert sharpe_rf <= sharpe_rf0


# ----- rolling_sharpe -----

def test_rolling_sharpe_warmup_is_nan():
    returns = pd.Series(np.random.normal(0, 0.01, 100))
    rolled = rolling_sharpe(returns, window=20)
    assert rolled.iloc[:19].isna().all()
    assert rolled.iloc[19:].notna().all()
```

## Anti-patterns

| Anti-pattern | Fix |
|---|---|
| `assert True` placeholder | Delete the test until you have something to assert |
| `assert thing == thing` (tautology) | Test against an expected value |
| Catching exceptions then asserting nothing | Use `pytest.raises` |
| 5+ assertions in one test | Split into separate tests |
| Test depends on test order | Each test must be independent |
| Test relies on real network/filesystem | Mock the boundary |
| `@patch` chained 6 levels deep | Refactor the code so it's testable |
| Tests that pass even with broken code | The test isn't testing what you think |
| `time.sleep(1)` in tests | Use `freezegun` or refactor to inject the clock |
| 100% coverage as a goal | Coverage is a tool, not a target |

## Coverage as a guide, not a target

Run coverage to find untested branches, but don't chase 100%. Some code (defensive `assert`s, `__repr__`, error paths for impossible-but-required errors) isn't worth testing. Aim for ~80% on business logic.

```bash
pytest --cov=myproject --cov-report=html
```

Then look at the report and ask: is this branch worth testing? If yes, add a test. If no, leave it uncovered.
