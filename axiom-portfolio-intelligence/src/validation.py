from __future__ import annotations

import pandas as pd

from src.config import REQUIRED_HOLDING_COLUMNS, ValidationResult


def validate_and_prepare_holdings(raw_holdings: pd.DataFrame) -> ValidationResult:
    """Validate uploaded holdings and return a normalized holdings table."""
    messages: list[str] = []
    warnings: list[str] = []
    errors: list[str] = []

    if raw_holdings is None or raw_holdings.empty:
        return ValidationResult(pd.DataFrame(), messages, warnings, ["No holdings were provided."])

    holdings = raw_holdings.copy()
    holdings.columns = [str(col).strip() for col in holdings.columns]
    missing = [col for col in REQUIRED_HOLDING_COLUMNS if col not in holdings.columns]
    if missing:
        return ValidationResult(pd.DataFrame(), messages, warnings, [f"Missing required columns: {', '.join(missing)}"])

    holdings = holdings[REQUIRED_HOLDING_COLUMNS].copy()
    holdings["Ticker"] = holdings["Ticker"].astype(str).str.strip().str.upper()
    holdings["Name"] = holdings["Name"].astype(str).str.strip()
    holdings["Asset Class"] = holdings["Asset Class"].astype(str).str.strip()
    holdings["Sector"] = holdings["Sector"].astype(str).str.strip()
    holdings["Weight"] = pd.to_numeric(holdings["Weight"], errors="coerce")

    invalid_ticker = holdings["Ticker"].eq("") | holdings["Ticker"].eq("NAN")
    if invalid_ticker.any():
        warnings.append(f"Excluded {int(invalid_ticker.sum())} row(s) with missing tickers.")
        holdings = holdings.loc[~invalid_ticker]

    invalid_weight = holdings["Weight"].isna() | (holdings["Weight"] <= 0)
    if invalid_weight.any():
        warnings.append(f"Excluded {int(invalid_weight.sum())} row(s) with non-positive or non-numeric weights.")
        holdings = holdings.loc[~invalid_weight]

    if holdings.empty:
        return ValidationResult(pd.DataFrame(), messages, warnings, ["No valid holdings remain after validation."])

    if holdings["Ticker"].duplicated().any():
        warnings.append("Duplicate tickers were combined by summing weights and retaining the first metadata row.")
        metadata = holdings.groupby("Ticker", as_index=False)[["Name", "Asset Class", "Sector"]].first()
        weights = holdings.groupby("Ticker", as_index=False)["Weight"].sum()
        holdings = metadata.merge(weights, on="Ticker", how="inner")

    weight_sum = float(holdings["Weight"].sum())
    if weight_sum <= 0:
        return ValidationResult(pd.DataFrame(), messages, warnings, ["Total portfolio weight must be positive."])

    if abs(weight_sum - 100.0) > 1e-8:
        messages.append(f"Weights summed to {weight_sum:.2f}% and were normalized to 100%.")
    holdings["Weight"] = holdings["Weight"] / weight_sum
    holdings = holdings.sort_values("Ticker").reset_index(drop=True)

    return ValidationResult(holdings, messages, warnings, errors)
