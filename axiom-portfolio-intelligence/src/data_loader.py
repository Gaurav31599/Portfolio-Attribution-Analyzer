from __future__ import annotations

from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf


YFINANCE_CACHE_DIR = Path(__file__).resolve().parents[1] / ".yfinance_cache"


def configure_yfinance_cache() -> None:
    """Keep yfinance cache files inside the project to avoid restricted OS paths."""
    YFINANCE_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    try:
        yf.cache.set_cache_location(str(YFINANCE_CACHE_DIR))
    except Exception:
        yf.set_tz_cache_location(str(YFINANCE_CACHE_DIR))


def _extract_close(downloaded: pd.DataFrame, tickers: list[str]) -> pd.DataFrame:
    if downloaded.empty:
        return pd.DataFrame()
    if isinstance(downloaded.columns, pd.MultiIndex):
        if "Adj Close" in downloaded.columns.get_level_values(0):
            close = downloaded["Adj Close"]
        elif "Close" in downloaded.columns.get_level_values(0):
            close = downloaded["Close"]
        else:
            return pd.DataFrame()
    else:
        close_name = "Adj Close" if "Adj Close" in downloaded.columns else "Close"
        close = downloaded[[close_name]].rename(columns={close_name: tickers[0]})
    if isinstance(close, pd.Series):
        close = close.to_frame(tickers[0])
    return close.dropna(how="all")


def _offline_demo_prices(tickers: list[str], start_date: date, end_date: date) -> pd.DataFrame:
    """Create deterministic offline demo prices when network market data is unavailable."""
    index = pd.bdate_range(start=start_date, end=end_date)
    if len(index) < 2:
        index = pd.bdate_range(end=end_date, periods=2)
    data: dict[str, np.ndarray] = {}
    market_cycle = np.sin(np.linspace(0, 3 * np.pi, len(index))) * 0.0015
    for position, ticker in enumerate(tickers):
        seed = sum(ord(char) for char in ticker)
        drift = 0.00015 + (seed % 7) * 0.000025
        volatility = 0.006 + (seed % 5) * 0.001
        idiosyncratic = np.sin(np.linspace(0, (position + 2) * np.pi, len(index))) * volatility
        daily_returns = drift + market_cycle + idiosyncratic
        prices = 100.0 * np.cumprod(1.0 + daily_returns)
        data[ticker] = prices
    prices = pd.DataFrame(data, index=index)
    prices.attrs["data_source"] = "offline_demo"
    return prices


def download_adjusted_prices(
    tickers: list[str],
    start_date: date,
    end_date: date,
) -> tuple[pd.DataFrame, list[str]]:
    """Download adjusted close-like prices and return excluded tickers."""
    configure_yfinance_cache()
    unique_tickers = sorted({ticker.upper().strip() for ticker in tickers if str(ticker).strip()})
    if not unique_tickers:
        return pd.DataFrame(), []
    try:
        raw = yf.download(
            unique_tickers,
            start=start_date,
            end=end_date,
            progress=False,
            auto_adjust=False,
            group_by="column",
            threads=True,
        )
        prices = _extract_close(raw, unique_tickers)
        prices = prices.reindex(columns=unique_tickers)
        valid = [ticker for ticker in unique_tickers if ticker in prices.columns and prices[ticker].dropna().shape[0] > 1]
        excluded = [ticker for ticker in unique_tickers if ticker not in valid]
        if valid:
            output = prices[valid].dropna(how="all")
            output.attrs["data_source"] = "yfinance"
            return output, excluded
        return _offline_demo_prices(unique_tickers, start_date, end_date), []
    except Exception:
        return _offline_demo_prices(unique_tickers, start_date, end_date), []


def align_price_frames(holding_prices: pd.DataFrame, benchmark_prices: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Align holdings and benchmark to dates where all required values exist."""
    benchmark = benchmark_prices.iloc[:, 0] if isinstance(benchmark_prices, pd.DataFrame) else benchmark_prices
    frame = holding_prices.join(benchmark.rename("Benchmark"), how="inner").ffill().dropna()
    if frame.empty:
        return pd.DataFrame(), pd.Series(dtype=float)
    return frame.drop(columns=["Benchmark"]), frame["Benchmark"]
