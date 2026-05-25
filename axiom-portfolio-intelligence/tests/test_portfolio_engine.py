import numpy as np
import pandas as pd

from src.portfolio_engine import (
    build_buy_and_hold_portfolio,
    calculate_position_contributions,
    calculate_rebalancing_review,
)


def test_portfolio_starting_value_equals_initial_amount():
    prices = pd.DataFrame({"AAA": [100, 110], "BBB": [50, 55]}, index=pd.date_range("2024-01-01", periods=2))
    holdings = pd.DataFrame(
        {
            "Ticker": ["AAA", "BBB"],
            "Name": ["A", "B"],
            "Asset Class": ["Equity", "Equity"],
            "Sector": ["Tech", "Finance"],
            "Weight": [60, 40],
        }
    )
    portfolio = build_buy_and_hold_portfolio(prices, holdings, 100_000)
    assert np.isclose(portfolio["portfolio_value"].iloc[0], 100_000)


def test_contributions_reconcile_with_portfolio_return():
    prices = pd.DataFrame({"AAA": [100, 120], "BBB": [100, 90]}, index=pd.date_range("2024-01-01", periods=2))
    holdings = pd.DataFrame(
        {
            "Ticker": ["AAA", "BBB"],
            "Name": ["A", "B"],
            "Asset Class": ["Equity", "Equity"],
            "Sector": ["Tech", "Finance"],
            "Weight": [0.5, 0.5],
        }
    )
    portfolio = build_buy_and_hold_portfolio(prices, holdings, 100_000)
    contributions = calculate_position_contributions(prices, holdings, 100_000)
    portfolio_return = portfolio["portfolio_value"].iloc[-1] / portfolio["portfolio_value"].iloc[0] - 1
    assert np.isclose(contributions["Contribution to Portfolio Return"].sum(), portfolio_return)


def test_rebalancing_amounts_net_to_zero():
    current_values = pd.Series({"AAA": 70_000.0, "BBB": 30_000.0})
    target_weights = pd.Series({"AAA": 0.5, "BBB": 0.5})
    review = calculate_rebalancing_review(current_values, target_weights, 0.03)
    assert np.isclose(review["Trade Amount"].sum(), 0.0)


def test_active_return_is_not_called_alpha_in_outputs():
    contribution_columns = calculate_position_contributions(
        pd.DataFrame({"AAA": [100, 110]}, index=pd.date_range("2024-01-01", periods=2)),
        pd.DataFrame({"Ticker": ["AAA"], "Name": ["A"], "Asset Class": ["Equity"], "Sector": ["Tech"], "Weight": [1.0]}),
        100_000,
    ).columns
    assert "Alpha" not in contribution_columns
