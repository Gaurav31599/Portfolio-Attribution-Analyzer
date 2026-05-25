# Axiom Portfolio Intelligence

A professional demonstration of explainable portfolio performance and risk intelligence using public market-data tooling, designed to show how verified analytics can support investment oversight and reporting workflows.

## Business Problem

Investment and wealth teams need auditable ways to translate holdings and market prices into performance, benchmark comparison, risk, stress testing, and executive reporting. This project shows a practical MVP of that workflow without pretending to be a trading system or investment advice engine.

## Who This Product Is For

- Asset managers and wealth platforms
- Financial risk and investment analytics teams
- Fintech product teams building reporting workflows
- Recruiters assessing Python, analytics, data validation, and financial product thinking

## Screenshots

After running the app, add screenshots of:

- Executive Overview KPI cards and growth chart
- Position Contribution & Benchmark Comparison
- Risk Analytics and correlation heatmap
- Stress Testing scenario results
- Rebalancing Review drift table

## Features

- Buy-and-hold portfolio construction from initial target weights
- Growth of portfolio value versus selected benchmark
- Active Return clearly labelled as portfolio return minus benchmark return
- Position-level contribution that reconciles to total portfolio return
- Annualised volatility, maximum drawdown, Sharpe, Sortino, beta, Jensen's alpha, tracking error, information ratio, VaR and CVaR
- Concentration, drawdown, volatility, active return, and diversification alerts
- Deterministic stress testing with editable scenario shocks
- Mechanical rebalancing review for analyst oversight
- Methodology and governance section for recruiter and interview discussion

## Analytics Methodology

The MVP assumes a buy-and-hold model portfolio with no external cash flows and no intra-period rebalancing. Initial weights are converted into notional allocations using a configured starting value. Units are derived from start prices, and daily portfolio value is calculated from those units.

Position contribution is calculated as:

```text
Initial Portfolio Weight x Holding Total Return
```

Active Return is:

```text
Portfolio Total Return - Benchmark Total Return
```

Annualised Jensen's Alpha is calculated separately as a CAPM-based metric using aligned daily returns, beta to benchmark, and the selected annual risk-free rate.

## Why This Matters Commercially

The project mirrors problems faced by platforms such as Aladdin-style risk systems, wealth technology providers, and investment reporting products: explain performance, identify risk, handle imperfect data, and present methodology clearly for analyst review.

## Technology Stack

- Python 3.11+
- Streamlit
- pandas and numpy
- yfinance for demonstration market data
- Plotly
- pytest

## Architecture

```text
axiom-portfolio-intelligence/
  app.py
  src/
    config.py
    data_loader.py
    validation.py
    portfolio_engine.py
    risk_engine.py
    scenario_engine.py
    ui_helpers.py
  tests/
  sample_data/
  .streamlit/
  README.md
  METHODOLOGY.md
```

The calculation engines are deliberately separated from the Streamlit UI so core methodology can be tested directly.

## Setup on Windows

Install Python 3.11 or later from [python.org](https://www.python.org/downloads/). During installation, select "Add Python to PATH".

Open PowerShell in the project folder:

```powershell
cd "C:\Users\varua\OneDrive\Documents\Portfolio Attribution\axiom-portfolio-intelligence"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

Run tests:

```powershell
pytest
```

## Sample Data

`sample_data/sample_holdings.csv` contains a five-position demonstration portfolio:

- Apple
- Microsoft
- Alphabet
- JPMorgan Chase
- SPDR Gold Shares

The app also loads this sample portfolio by default.

## Financial Governance

This is not investment advice and not a live production platform.

## Known Limitations and Production Roadmap

- yfinance is demonstration data only
- no transaction history or external cash-flow modelling
- no benchmark constituent exposures
- no full Brinson attribution
- no authentication, audit logging, entitlements, or production monitoring
- no live trading or order management

Production extensions would include governed licensed data, benchmark holdings, transaction lots, data lineage, user access controls, audit logs, and deployment monitoring.

## CV-Ready Project Bullets

- Built a modular Python/Streamlit portfolio intelligence dashboard covering buy-and-hold performance, benchmark comparison, contribution analysis, risk metrics, stress testing, and rebalancing review.
- Implemented tested financial analytics including contribution reconciliation, drawdown, tracking error, information ratio, beta, Jensen's alpha, VaR/CVaR, and deterministic scenario analysis with clear governance boundaries.

## Interview Talking Points

- Why Active Return is not the same as alpha
- How contribution reconciles under a buy-and-hold initial-weight model
- Why full Brinson attribution requires benchmark constituent exposures
- What would need to change for institutional production deployment

## Suggested GitHub Repository Description

Institutional-style portfolio performance, contribution, risk, stress testing, and rebalancing dashboard built with Python and Streamlit.
