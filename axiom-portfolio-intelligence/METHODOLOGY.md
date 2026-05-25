# Methodology

## Adjusted Prices

The app uses adjusted historical close-like prices from yfinance for demonstration purposes. Adjusted prices are suitable for a portfolio project because they reflect the broad effect of dividends and corporate actions better than raw close prices. In production, this would be replaced by governed licensed market data with lineage, validation, and vendor controls.

## Buy-and-Hold Portfolio Value

The MVP assumes:

- no external cash flows
- no intra-period rebalancing
- initial target weights only
- a configurable starting notional such as £100,000

For each holding:

```text
Starting Allocation = Initial Portfolio Value x Initial Weight
Units = Starting Allocation / Start Price
Daily Position Value = Units x Daily Price
Portfolio Value = Sum of Daily Position Values
```

Weights drift naturally as prices move.

## Position Contribution

Security-level contribution is:

```text
Contribution to Portfolio Return = Initial Portfolio Weight x Holding Total Return
```

Under this initial-weight buy-and-hold construction, the sum of position contributions reconciles to the total portfolio return apart from floating-point precision.

## Active Return Is Not Alpha

Active Return is a simple benchmark comparison:

```text
Active Return = Portfolio Total Return - Benchmark Total Return
```

It is not labelled as alpha because it does not adjust for market beta or risk-free rate. Calling this alpha would overstate the methodology.

## Jensen's Alpha

Annualised Jensen's Alpha is calculated separately using aligned daily portfolio and benchmark returns:

```text
Daily Alpha = mean(Portfolio Return - Daily Risk-Free Rate)
              - Beta x mean(Benchmark Return - Daily Risk-Free Rate)
Annualised Jensen's Alpha = Daily Alpha x 252
```

Beta is calculated as covariance of portfolio and benchmark returns divided by benchmark variance.

## Risk Metrics

- Annualised return: compounded daily return annualised using 252 trading days.
- Annualised volatility: standard deviation of daily returns multiplied by square root of 252.
- Maximum drawdown: worst percentage fall from a prior portfolio value peak.
- Sharpe ratio: annualised excess return per unit of total volatility.
- Sortino ratio: annualised excess return per unit of downside volatility.
- Beta: sensitivity of portfolio returns to benchmark returns.
- Tracking error: annualised standard deviation of active daily returns.
- Information ratio: active daily return divided by daily tracking error, annualised.
- Historical VaR 95%: fifth percentile daily return.
- Historical CVaR 95%: average return in the tail at or below the VaR threshold.

## Stress Tests

Stress tests apply deterministic user-defined shocks by sector, asset class, or holding. They are not forecasts, probabilities, or investment recommendations. They are transparent sensitivity checks for analyst review.

## Brinson Attribution

Full Brinson allocation and selection attribution is not included in this MVP because it requires benchmark constituent weights and grouped benchmark returns. The current module is correctly labelled as Position Contribution & Benchmark Comparison.

## Production Deployment Requirements

Institutional production deployment would require:

- licensed market data
- data quality controls and lineage
- transaction and cash-flow history
- benchmark constituent data
- audit logging
- user authentication and entitlements
- monitoring, alerting, and deployment controls
- formal review of financial methodology and regulatory language
