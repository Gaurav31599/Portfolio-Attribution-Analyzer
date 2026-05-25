from __future__ import annotations

import pandas as pd


SCENARIOS: dict[str, dict[str, float]] = {
    "Broad Equity Sell-Off": {"Equity": -0.20, "Commodity ETF": 0.05, "Gold": 0.05},
    "Technology Correction": {"Technology": -0.25, "Communication Services": -0.12, "Financials": -0.05, "Gold": 0.04},
    "Inflation / Rate Shock": {"Technology": -0.15, "Communication Services": -0.10, "Financials": -0.03, "Gold": 0.10},
    "Defensive Rotation": {"Technology": -0.10, "Communication Services": -0.07, "Financials": 0.02, "Gold": 0.08},
}


def _shock_for_position(row: pd.Series, shocks: dict[str, float]) -> float:
    ticker = str(row.get("Ticker", "")).upper()
    sector = str(row.get("Sector", ""))
    asset_class = str(row.get("Asset Class", ""))
    return float(shocks.get(ticker, shocks.get(sector, shocks.get(asset_class, 0.0))))


def apply_sector_scenario(current_positions: pd.DataFrame, selected_scenario: dict[str, float]) -> pd.DataFrame:
    """Apply deterministic shocks by ticker, sector, or asset class to current positions."""
    positions = current_positions.copy()
    positions["Shock"] = positions.apply(lambda row: _shock_for_position(row, selected_scenario), axis=1)
    positions["Stress Impact"] = positions["Current Value"] * positions["Shock"]
    positions["Stressed Value"] = positions["Current Value"] + positions["Stress Impact"]
    return positions


def apply_custom_scenario(current_positions: pd.DataFrame, custom_shocks: dict[str, float]) -> pd.DataFrame:
    """Apply user-defined deterministic shocks by ticker, sector, or asset class."""
    return apply_sector_scenario(current_positions, custom_shocks)


def summarise_scenario_impact(results: pd.DataFrame) -> dict[str, object]:
    """Summarise portfolio-level and contributor-level scenario impact."""
    total_current = float(results["Current Value"].sum())
    total_impact = float(results["Stress Impact"].sum())
    stressed_value = total_current + total_impact
    impact_pct = total_impact / total_current if total_current else 0.0
    largest_downside = results.sort_values("Stress Impact").iloc[0].to_dict() if not results.empty else {}
    best_offset = results.sort_values("Stress Impact", ascending=False).iloc[0].to_dict() if not results.empty else {}
    sector_impact = results.groupby("Sector", as_index=False)["Stress Impact"].sum().sort_values("Stress Impact")
    return {
        "Estimated Portfolio Impact": total_impact,
        "Estimated Portfolio Impact %": impact_pct,
        "Estimated Stressed Portfolio Value": stressed_value,
        "Largest Downside Contributor": largest_downside,
        "Best Offsetting Contributor": best_offset,
        "Sector Impact": sector_impact,
    }
