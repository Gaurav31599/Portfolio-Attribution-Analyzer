from __future__ import annotations

from dataclasses import dataclass


APP_TITLE = "Axiom Portfolio Intelligence"
APP_SUBTITLE = "Performance, Attribution and Risk Oversight Dashboard"
TRADING_DAYS = 252
DEFAULT_INITIAL_VALUE = 100_000.0
DEFAULT_RISK_FREE_RATE = 0.04
DEFAULT_CONCENTRATION_THRESHOLD = 0.25
DEFAULT_SECTOR_THRESHOLD = 0.50
DEFAULT_DRIFT_TOLERANCE = 0.03

BENCHMARKS = {
    "S&P 500": "^GSPC",
    "Nasdaq 100": "^NDX",
    "Dow Jones": "^DJI",
}

REQUIRED_HOLDING_COLUMNS = ["Ticker", "Name", "Asset Class", "Sector", "Weight"]

DEFAULT_HOLDINGS = [
    {"Ticker": "AAPL", "Name": "Apple Inc", "Asset Class": "Equity", "Sector": "Technology", "Weight": 8},
    {"Ticker": "MSFT", "Name": "Microsoft Corp", "Asset Class": "Equity", "Sector": "Technology", "Weight": 8},
    {"Ticker": "NVDA", "Name": "NVIDIA Corp", "Asset Class": "Equity", "Sector": "Technology", "Weight": 7},
    {"Ticker": "GOOGL", "Name": "Alphabet Inc", "Asset Class": "Equity", "Sector": "Communication Services", "Weight": 6},
    {"Ticker": "META", "Name": "Meta Platforms Inc", "Asset Class": "Equity", "Sector": "Communication Services", "Weight": 5},
    {"Ticker": "AMZN", "Name": "Amazon.com Inc", "Asset Class": "Equity", "Sector": "Consumer Discretionary", "Weight": 6},
    {"Ticker": "TSLA", "Name": "Tesla Inc", "Asset Class": "Equity", "Sector": "Consumer Discretionary", "Weight": 4},
    {"Ticker": "JPM", "Name": "JPMorgan Chase", "Asset Class": "Equity", "Sector": "Financials", "Weight": 6},
    {"Ticker": "BAC", "Name": "Bank of America Corp", "Asset Class": "Equity", "Sector": "Financials", "Weight": 4},
    {"Ticker": "XOM", "Name": "Exxon Mobil Corp", "Asset Class": "Equity", "Sector": "Energy", "Weight": 5},
    {"Ticker": "JNJ", "Name": "Johnson & Johnson", "Asset Class": "Equity", "Sector": "Health Care", "Weight": 5},
    {"Ticker": "PFE", "Name": "Pfizer Inc", "Asset Class": "Equity", "Sector": "Health Care", "Weight": 4},
    {"Ticker": "DIS", "Name": "Walt Disney Co", "Asset Class": "Equity", "Sector": "Communication Services", "Weight": 4},
    {"Ticker": "INTC", "Name": "Intel Corp", "Asset Class": "Equity", "Sector": "Technology", "Weight": 4},
    {"Ticker": "WBA", "Name": "Walgreens Boots Alliance", "Asset Class": "Equity", "Sector": "Consumer Staples", "Weight": 3},
    {"Ticker": "F", "Name": "Ford Motor Co", "Asset Class": "Equity", "Sector": "Consumer Discretionary", "Weight": 3},
    {"Ticker": "T", "Name": "AT&T Inc", "Asset Class": "Equity", "Sector": "Communication Services", "Weight": 3},
    {"Ticker": "GLD", "Name": "SPDR Gold Shares", "Asset Class": "Commodity ETF", "Sector": "Gold", "Weight": 5},
    {"Ticker": "TLT", "Name": "iShares 20+ Year Treasury Bond ETF", "Asset Class": "Bond ETF", "Sector": "Fixed Income", "Weight": 5},
    {"Ticker": "IWM", "Name": "iShares Russell 2000 ETF", "Asset Class": "Equity ETF", "Sector": "Small Cap", "Weight": 5},
]


@dataclass(frozen=True)
class ValidationResult:
    holdings: object
    messages: list[str]
    warnings: list[str]
    errors: list[str]
