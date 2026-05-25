from __future__ import annotations

import numpy as np
import pandas as pd


def prepare_holdings(holdings_df: pd.DataFrame) -> pd.DataFrame:
    """Return holdings with decimal weights normalized to one."""
    holdings = holdings_df.copy()
    if "Weight" not in holdings.columns:
        raise ValueError("Holdings must include a Weight column.")
    holdings["Ticker"] = holdings["Ticker"].astype(str).str.upper().str.strip()
    holdings["Weight"] = pd.to_numeric(holdings["Weight"], errors="coerce")
    if holdings["Weight"].max() > 1.0:
        holdings["Weight"] = holdings["Weight"] / 100.0
    total = holdings["Weight"].sum()
    if not np.isfinite(total) or total <= 0:
        raise ValueError("Holdings weights must sum to a positive value.")
    holdings["Weight"] = holdings["Weight"] / total
    return holdings.reset_index(drop=True)


def _clean_prices(prices: pd.DataFrame, tickers: list[str]) -> pd.DataFrame:
    clean = prices.copy()
    clean = clean.loc[:, [ticker for ticker in tickers if ticker in clean.columns]]
    clean = clean.dropna(how="all").ffill().dropna(axis=1, how="any")
    return clean


def build_buy_and_hold_portfolio(
    prices: pd.DataFrame,
    holdings_df: pd.DataFrame,
    initial_value: float,
) -> dict[str, pd.DataFrame | pd.Series]:
    """Build a no-cash-flow buy-and-hold portfolio from start prices and target weights."""
    holdings = prepare_holdings(holdings_df)
    tickers = holdings["Ticker"].tolist()
    aligned_prices = _clean_prices(prices, tickers)
    available = [ticker for ticker in tickers if ticker in aligned_prices.columns]
    if not available:
        raise ValueError("No valid price series are available for the supplied holdings.")
    holdings = holdings[holdings["Ticker"].isin(available)].copy()
    holdings["Weight"] = holdings["Weight"] / holdings["Weight"].sum()
    aligned_prices = aligned_prices[holdings["Ticker"].tolist()]

    start_prices = aligned_prices.iloc[0]
    starting_allocations = holdings.set_index("Ticker")["Weight"] * float(initial_value)
    units = starting_allocations / start_prices
    position_values = aligned_prices.mul(units, axis=1)
    portfolio_value = position_values.sum(axis=1)
    current_values = position_values.iloc[-1]
    current_weights = current_values / current_values.sum()

    return {
        "prices": aligned_prices,
        "holdings": holdings,
        "units": units,
        "position_values": position_values,
        "portfolio_value": portfolio_value,
        "current_values": current_values,
        "current_weights": current_weights,
    }


def calculate_position_contributions(
    prices: pd.DataFrame,
    holdings_df: pd.DataFrame,
    initial_value: float,
) -> pd.DataFrame:
    """Calculate initial-weight buy-and-hold return contributions by security."""
    portfolio = build_buy_and_hold_portfolio(prices, holdings_df, initial_value)
    holdings = portfolio["holdings"].copy()
    price_frame = portfolio["prices"]
    start_prices = price_frame.iloc[0]
    end_prices = price_frame.iloc[-1]
    returns = (end_prices / start_prices) - 1.0
    current_weights = portfolio["current_weights"]

    result = holdings.set_index("Ticker").copy()
    result["Initial Weight"] = result["Weight"]
    result["Current Weight"] = current_weights
    result["Holding Cumulative Return"] = returns
    result["Contribution to Portfolio Return"] = result["Initial Weight"] * result["Holding Cumulative Return"]
    result["Contribution Rank"] = result["Contribution to Portfolio Return"].rank(ascending=False, method="dense").astype(int)
    return result.reset_index()


def calculate_current_weights(portfolio_positions: pd.DataFrame | pd.Series) -> pd.Series:
    """Calculate current position weights from a vector or final row of position values."""
    values = portfolio_positions.iloc[-1] if isinstance(portfolio_positions, pd.DataFrame) else portfolio_positions
    total = values.sum()
    if total == 0:
        return values * np.nan
    return values / total


def calculate_rebalancing_review(
    current_values: pd.Series,
    target_weights: pd.Series,
    tolerance: float,
) -> pd.DataFrame:
    """Calculate mechanical trades needed to restore original target allocation."""
    current_values = current_values.astype(float)
    target_weights = target_weights.astype(float)
    target_weights = target_weights / target_weights.sum()
    current_total = current_values.sum()
    current_weights = current_values / current_total
    target_values = target_weights * current_total
    trade_amount = target_values - current_values
    drift = current_weights - target_weights
    action = np.where(drift > tolerance, "Reduce", np.where(drift < -tolerance, "Increase", "Within tolerance"))
    return pd.DataFrame(
        {
            "Ticker": current_values.index,
            "Current Value": current_values.values,
            "Target Value": target_values.reindex(current_values.index).values,
            "Current Weight": current_weights.values,
            "Target Weight": target_weights.reindex(current_values.index).values,
            "Weight Drift": drift.values,
            "Trade Amount": trade_amount.reindex(current_values.index).values,
            "Review Action": action,
        }
    )
