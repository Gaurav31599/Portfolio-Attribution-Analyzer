from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import TRADING_DAYS


def _align_returns(a: pd.Series, b: pd.Series) -> tuple[pd.Series, pd.Series]:
    frame = pd.concat([a.rename("a"), b.rename("b")], axis=1).dropna()
    return frame["a"], frame["b"]


def calculate_daily_returns(value_series: pd.Series) -> pd.Series:
    """Calculate simple daily returns from a portfolio or benchmark value series."""
    return value_series.astype(float).pct_change().replace([np.inf, -np.inf], np.nan).dropna()


def calculate_annualised_return(returns: pd.Series) -> float:
    if returns.empty:
        return np.nan
    cumulative = (1.0 + returns).prod()
    years = len(returns) / TRADING_DAYS
    return cumulative ** (1.0 / years) - 1.0 if years > 0 else np.nan


def calculate_annualised_volatility(returns: pd.Series) -> float:
    return float(returns.std(ddof=1) * np.sqrt(TRADING_DAYS)) if len(returns) > 1 else np.nan


def calculate_max_drawdown(value_series: pd.Series) -> float:
    values = value_series.astype(float).dropna()
    if values.empty:
        return np.nan
    running_max = values.cummax()
    drawdowns = values / running_max - 1.0
    return float(drawdowns.min())


def _daily_rf(annual_risk_free_rate: float) -> float:
    return (1.0 + annual_risk_free_rate) ** (1.0 / TRADING_DAYS) - 1.0


def calculate_sharpe_ratio(returns: pd.Series, annual_risk_free_rate: float) -> float:
    if len(returns) < 2:
        return np.nan
    excess = returns - _daily_rf(annual_risk_free_rate)
    denom = returns.std(ddof=1)
    return float(excess.mean() / denom * np.sqrt(TRADING_DAYS)) if denom != 0 else np.nan


def calculate_sortino_ratio(returns: pd.Series, annual_risk_free_rate: float) -> float:
    if len(returns) < 2:
        return np.nan
    excess = returns - _daily_rf(annual_risk_free_rate)
    downside = excess[excess < 0]
    downside_std = downside.std(ddof=1)
    return float(excess.mean() / downside_std * np.sqrt(TRADING_DAYS)) if len(downside) > 1 and downside_std != 0 else np.nan


def calculate_beta(portfolio_returns: pd.Series, benchmark_returns: pd.Series) -> float:
    p, b = _align_returns(portfolio_returns, benchmark_returns)
    if len(p) < 2 or b.var(ddof=1) == 0:
        return np.nan
    return float(p.cov(b) / b.var(ddof=1))


def calculate_jensens_alpha(
    portfolio_returns: pd.Series,
    benchmark_returns: pd.Series,
    annual_risk_free_rate: float,
) -> float:
    p, b = _align_returns(portfolio_returns, benchmark_returns)
    if len(p) < 2:
        return np.nan
    beta = calculate_beta(p, b)
    if np.isnan(beta):
        return np.nan
    daily_rf = _daily_rf(annual_risk_free_rate)
    daily_alpha = (p - daily_rf).mean() - beta * (b - daily_rf).mean()
    return float(daily_alpha * TRADING_DAYS)


def calculate_tracking_error(portfolio_returns: pd.Series, benchmark_returns: pd.Series) -> float:
    p, b = _align_returns(portfolio_returns, benchmark_returns)
    active = p - b
    return float(active.std(ddof=1) * np.sqrt(TRADING_DAYS)) if len(active) > 1 else np.nan


def calculate_information_ratio(portfolio_returns: pd.Series, benchmark_returns: pd.Series) -> float:
    p, b = _align_returns(portfolio_returns, benchmark_returns)
    active = p - b
    tracking_error_daily = active.std(ddof=1)
    return float(active.mean() / tracking_error_daily * np.sqrt(TRADING_DAYS)) if len(active) > 1 and tracking_error_daily != 0 else np.nan


def calculate_historical_var(returns: pd.Series, confidence: float = 0.95) -> float:
    clean = returns.dropna()
    return float(np.quantile(clean, 1.0 - confidence)) if not clean.empty else np.nan


def calculate_historical_cvar(returns: pd.Series, confidence: float = 0.95) -> float:
    clean = returns.dropna()
    if clean.empty:
        return np.nan
    var = calculate_historical_var(clean, confidence)
    tail = clean[clean <= var]
    return float(tail.mean()) if not tail.empty else np.nan


def calculate_rolling_volatility(returns: pd.Series, window: int = 30) -> pd.Series:
    return returns.rolling(window).std(ddof=1) * np.sqrt(TRADING_DAYS)


def calculate_rolling_beta(portfolio_returns: pd.Series, benchmark_returns: pd.Series, window: int = 60) -> pd.Series:
    p, b = _align_returns(portfolio_returns, benchmark_returns)
    covariance = p.rolling(window).cov(b)
    variance = b.rolling(window).var(ddof=1)
    return covariance / variance


def calculate_risk_metrics(
    portfolio_value: pd.Series,
    portfolio_returns: pd.Series,
    benchmark_returns: pd.Series,
    annual_risk_free_rate: float,
) -> dict[str, float]:
    return {
        "Annualised Return": calculate_annualised_return(portfolio_returns),
        "Annualised Volatility": calculate_annualised_volatility(portfolio_returns),
        "Maximum Drawdown": calculate_max_drawdown(portfolio_value),
        "Sharpe Ratio": calculate_sharpe_ratio(portfolio_returns, annual_risk_free_rate),
        "Sortino Ratio": calculate_sortino_ratio(portfolio_returns, annual_risk_free_rate),
        "Beta": calculate_beta(portfolio_returns, benchmark_returns),
        "Annualised Jensen's Alpha (CAPM-based)": calculate_jensens_alpha(portfolio_returns, benchmark_returns, annual_risk_free_rate),
        "Tracking Error": calculate_tracking_error(portfolio_returns, benchmark_returns),
        "Information Ratio": calculate_information_ratio(portfolio_returns, benchmark_returns),
        "Historical Daily VaR 95%": calculate_historical_var(portfolio_returns, 0.95),
        "Historical Daily CVaR 95%": calculate_historical_cvar(portfolio_returns, 0.95),
    }
