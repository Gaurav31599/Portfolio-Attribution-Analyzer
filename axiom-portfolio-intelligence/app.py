from __future__ import annotations

from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from src.config import (
    APP_SUBTITLE,
    APP_TITLE,
    BENCHMARKS,
    DEFAULT_CONCENTRATION_THRESHOLD,
    DEFAULT_DRIFT_TOLERANCE,
    DEFAULT_HOLDINGS,
    DEFAULT_INITIAL_VALUE,
    DEFAULT_RISK_FREE_RATE,
    DEFAULT_SECTOR_THRESHOLD,
)
from src.data_loader import align_price_frames, download_adjusted_prices
from src.portfolio_engine import (
    build_buy_and_hold_portfolio,
    calculate_position_contributions,
    calculate_rebalancing_review,
)
from src.risk_engine import (
    calculate_daily_returns,
    calculate_max_drawdown,
    calculate_risk_metrics,
    calculate_rolling_beta,
    calculate_rolling_volatility,
)
from src.scenario_engine import SCENARIOS, apply_custom_scenario, apply_sector_scenario, summarise_scenario_impact
from src.ui_helpers import (
    apply_theme,
    bar_chart,
    drawdown_series,
    fmt_currency,
    fmt_number,
    fmt_pct,
    kpi_card,
    line_chart,
    style_percent_table,
)
from src.validation import validate_and_prepare_holdings


st.set_page_config(page_title=APP_TITLE, page_icon=":bar_chart:", layout="wide")
apply_theme()


DATA_CACHE_VERSION = "offline-fallback-v2"


@st.cache_data(show_spinner=False, ttl=3600)
def cached_prices(
    tickers: tuple[str, ...],
    start_date: date,
    end_date: date,
    cache_version: str = DATA_CACHE_VERSION,
) -> tuple[pd.DataFrame, list[str]]:
    return download_adjusted_prices(list(tickers), start_date, end_date)


def default_holdings() -> pd.DataFrame:
    return pd.DataFrame(DEFAULT_HOLDINGS)


def metric_frame(metrics: dict[str, float]) -> pd.DataFrame:
    return pd.DataFrame({"Metric": list(metrics.keys()), "Value": list(metrics.values())})


def formatted_metric_frame(metrics: dict[str, float]) -> pd.DataFrame:
    percent_metrics = {
        "Annualised Return",
        "Annualised Volatility",
        "Maximum Drawdown",
        "Annualised Jensen's Alpha (CAPM-based)",
        "Tracking Error",
        "Historical Daily VaR 95%",
        "Historical Daily CVaR 95%",
    }
    rows = []
    for name, value in metrics.items():
        rows.append(
            {
                "Metric": name,
                "Value": fmt_pct(value) if name in percent_metrics else fmt_number(value),
            }
        )
    return pd.DataFrame(rows)


def build_current_positions(portfolio: dict, holdings: pd.DataFrame) -> pd.DataFrame:
    values = portfolio["current_values"].rename("Current Value").reset_index().rename(columns={"index": "Ticker"})
    return holdings.merge(values, on="Ticker", how="inner")


def build_alerts(
    contribution_df: pd.DataFrame,
    current_positions: pd.DataFrame,
    portfolio_return: float,
    benchmark_return: float,
    max_drawdown: float,
    concentration_threshold: float,
    sector_threshold: float,
    benchmark_volatility: float,
    portfolio_volatility: float,
    correlation_matrix: pd.DataFrame,
) -> list[str]:
    alerts: list[str] = []
    heavy = contribution_df.loc[contribution_df["Current Weight"] > concentration_threshold]
    for _, row in heavy.iterrows():
        alerts.append(f"{row['Ticker']} current weight is {fmt_pct(row['Current Weight'])}, above the single-holding threshold.")
    sector_weights = current_positions.groupby("Sector")["Current Value"].sum()
    sector_weights = sector_weights / sector_weights.sum()
    for sector, weight in sector_weights.items():
        if weight > sector_threshold:
            alerts.append(f"{sector} sector exposure is {fmt_pct(weight)}, above the sector threshold.")
    if max_drawdown < -0.20:
        alerts.append(f"Maximum drawdown is {fmt_pct(max_drawdown)}, requiring analyst review.")
    if portfolio_return < benchmark_return:
        alerts.append("Portfolio underperformed the selected benchmark over the aligned analysis period.")
    if np.isfinite(portfolio_volatility) and np.isfinite(benchmark_volatility) and portfolio_volatility > benchmark_volatility * 1.25:
        alerts.append("Portfolio annualised volatility is materially above benchmark volatility.")
    if correlation_matrix.shape[0] > 1:
        upper = correlation_matrix.where(np.triu(np.ones(correlation_matrix.shape), k=1).astype(bool))
        if upper.max().max() > 0.85:
            alerts.append("At least one holding pair has high historical return correlation, suggesting diversification weakness.")
    return alerts or ["No configured risk alert threshold was breached."]


with st.sidebar:
    st.title("Controls")
    uploaded_file = st.file_uploader("Upload holdings CSV", type=["csv"], help="Expected columns: Ticker, Name, Asset Class, Sector, Weight")
    benchmark_name = st.selectbox("Benchmark", list(BENCHMARKS.keys()), index=0)
    today = date.today()
    start_date = st.date_input("Start date", today - timedelta(days=365 * 2))
    end_date = st.date_input("End date", today)
    annual_rf = st.number_input("Annual risk-free rate", min_value=0.0, max_value=0.25, value=DEFAULT_RISK_FREE_RATE, step=0.005, format="%.3f")
    initial_value = st.number_input("Portfolio notional", min_value=1_000.0, value=DEFAULT_INITIAL_VALUE, step=10_000.0)
    concentration_threshold = st.slider("Single holding alert threshold", 0.05, 0.75, DEFAULT_CONCENTRATION_THRESHOLD, 0.01)
    sector_threshold = st.slider("Sector concentration alert threshold", 0.10, 1.00, DEFAULT_SECTOR_THRESHOLD, 0.01)
    drift_tolerance = st.slider("Rebalancing drift tolerance", 0.005, 0.15, DEFAULT_DRIFT_TOLERANCE, 0.005)

st.markdown(
    f"""
    <div class="axiom-header">
        <h1>{APP_TITLE}</h1>
        <div class="axiom-subtitle">{APP_SUBTITLE}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

if start_date >= end_date:
    st.error("Start date must be before end date.")
    st.stop()

raw_holdings = pd.read_csv(uploaded_file) if uploaded_file else default_holdings()
validation = validate_and_prepare_holdings(raw_holdings)
for message in validation.messages:
    st.info(message)
for warning in validation.warnings:
    st.warning(warning)
if validation.errors:
    for error in validation.errors:
        st.error(error)
    st.stop()

holdings = validation.holdings
tickers = holdings["Ticker"].tolist()
benchmark_ticker = BENCHMARKS[benchmark_name]

with st.spinner("Downloading demonstration market data from yfinance..."):
    holding_prices_raw, excluded_tickers = cached_prices(tuple(tickers), start_date, end_date, DATA_CACHE_VERSION)
    benchmark_prices_raw, benchmark_excluded = cached_prices((benchmark_ticker,), start_date, end_date, DATA_CACHE_VERSION)

offline_demo_mode = (
    holding_prices_raw.attrs.get("data_source") == "offline_demo"
    or benchmark_prices_raw.attrs.get("data_source") == "offline_demo"
)
if offline_demo_mode:
    st.warning(
        "Live yfinance data could not be retrieved in this environment, so the dashboard is using deterministic offline demo prices. "
        "Use these only to review application behaviour, not market performance."
    )
if excluded_tickers:
    st.warning(f"Excluded tickers without sufficient data: {', '.join(excluded_tickers)}")
holdings = holdings[~holdings["Ticker"].isin(excluded_tickers)].copy()
if holdings.empty or holding_prices_raw.empty or benchmark_prices_raw.empty or benchmark_excluded:
    st.error("No analyzable market data is available for the selected holdings and benchmark.")
    st.stop()

holding_prices, benchmark_price = align_price_frames(holding_prices_raw[holdings["Ticker"].tolist()], benchmark_prices_raw)
if holding_prices.empty or benchmark_price.empty:
    st.error("Holdings and benchmark could not be aligned on a common date range.")
    st.stop()

portfolio = build_buy_and_hold_portfolio(holding_prices, holdings, initial_value)
holdings = portfolio["holdings"]
portfolio_value = portfolio["portfolio_value"]
benchmark_growth = benchmark_price / benchmark_price.iloc[0] * initial_value
portfolio_returns = calculate_daily_returns(portfolio_value)
benchmark_returns = calculate_daily_returns(benchmark_price)
aligned_return_frame = pd.concat([portfolio_returns.rename("Portfolio"), benchmark_returns.rename("Benchmark")], axis=1).dropna()
portfolio_returns = aligned_return_frame["Portfolio"]
benchmark_returns = aligned_return_frame["Benchmark"]

portfolio_total_return = portfolio_value.iloc[-1] / portfolio_value.iloc[0] - 1.0
benchmark_total_return = benchmark_price.iloc[-1] / benchmark_price.iloc[0] - 1.0
active_return = portfolio_total_return - benchmark_total_return
metrics = calculate_risk_metrics(portfolio_value, portfolio_returns, benchmark_returns, annual_rf)
benchmark_volatility = float(benchmark_returns.std(ddof=1) * np.sqrt(252)) if len(benchmark_returns) > 1 else np.nan

contribution_df = calculate_position_contributions(holding_prices, holdings, initial_value)
contribution_df["Relative Performance vs Benchmark"] = contribution_df["Holding Cumulative Return"] - benchmark_total_return
current_positions = build_current_positions(portfolio, holdings)
target_weights = holdings.set_index("Ticker")["Weight"]
rebalancing = calculate_rebalancing_review(portfolio["current_values"], target_weights, drift_tolerance)
correlation_matrix = holding_prices.pct_change().dropna().corr()

portfolio_max_drawdown = calculate_max_drawdown(portfolio_value)
alerts = build_alerts(
    contribution_df,
    current_positions,
    portfolio_total_return,
    benchmark_total_return,
    portfolio_max_drawdown,
    concentration_threshold,
    sector_threshold,
    benchmark_volatility,
    metrics["Annualised Volatility"],
    correlation_matrix,
)

tabs = st.tabs(
    [
        "Executive Overview",
        "Portfolio Input & Validation",
        "Contribution & Benchmark",
        "Risk Analytics",
        "Stress Testing",
        "Rebalancing Review",
        "Methodology & Governance",
    ]
)

with tabs[0]:
    st.caption(
        f"Data source: {'offline deterministic demo prices' if offline_demo_mode else 'yfinance demonstration adjusted close data'} | Last refresh: {datetime.now():%Y-%m-%d %H:%M} | "
        f"Aligned period: {portfolio_value.index.min().date()} to {portfolio_value.index.max().date()} | Benchmark: {benchmark_name}"
    )
    st.markdown(
        '<div class="note-box">Methodology: buy-and-hold model portfolio, initial weights, no external cash flows, no rebalancing during the analysis period, adjusted price data for demonstration use.</div>',
        unsafe_allow_html=True,
    )
    cols = st.columns(4)
    with cols[0]:
        kpi_card("Portfolio Total Return", fmt_pct(portfolio_total_return), portfolio_total_return >= 0)
    with cols[1]:
        kpi_card("Benchmark Total Return", fmt_pct(benchmark_total_return), benchmark_total_return >= 0)
    with cols[2]:
        kpi_card("Active Return", fmt_pct(active_return), active_return >= 0)
    with cols[3]:
        kpi_card("Annualised Volatility", fmt_pct(metrics["Annualised Volatility"]))
    cols = st.columns(4)
    with cols[0]:
        kpi_card("Maximum Drawdown", fmt_pct(metrics["Maximum Drawdown"]), metrics["Maximum Drawdown"] >= -0.10)
    with cols[1]:
        kpi_card("Sharpe Ratio", fmt_number(metrics["Sharpe Ratio"]), metrics["Sharpe Ratio"] >= 0)
    with cols[2]:
        kpi_card("Tracking Error", fmt_pct(metrics["Tracking Error"]))
    with cols[3]:
        kpi_card("Information Ratio", fmt_number(metrics["Information Ratio"]), metrics["Information Ratio"] >= 0)

    st.plotly_chart(line_chart({"Portfolio": portfolio_value, benchmark_name: benchmark_growth}, "Growth of £100,000", "Value"), use_container_width=True)
    left, right = st.columns(2)
    with left:
        st.plotly_chart(line_chart({"Drawdown": drawdown_series(portfolio_value)}, "Portfolio Drawdown", "Drawdown"), use_container_width=True)
    with right:
        sorted_contrib = contribution_df.sort_values("Contribution to Portfolio Return", ascending=False)
        st.plotly_chart(bar_chart(sorted_contrib, "Ticker", "Contribution to Portfolio Return", "Position Contribution to Return"), use_container_width=True)

    weight_df = contribution_df[["Ticker", "Initial Weight", "Current Weight"]].melt("Ticker", var_name="Weight Type", value_name="Weight")
    st.plotly_chart(bar_chart(weight_df, "Ticker", "Weight", "Current Portfolio Weights versus Initial Weights", "Weight Type"), use_container_width=True)

    st.subheader("Executive Insight Panel")
    top = contribution_df.sort_values("Contribution to Portfolio Return", ascending=False).iloc[0]
    bottom = contribution_df.sort_values("Contribution to Portfolio Return").iloc[0]
    st.write(f"Largest positive contributor: **{top['Ticker']}** at {fmt_pct(top['Contribution to Portfolio Return'])}.")
    st.write(f"Largest detractor: **{bottom['Ticker']}** at {fmt_pct(bottom['Contribution to Portfolio Return'])}.")
    st.write(f"The portfolio {'outperformed' if active_return >= 0 else 'underperformed'} the benchmark by **{fmt_pct(active_return)}**.")
    for alert in alerts:
        if alert == "No configured risk alert threshold was breached.":
            st.success(alert)
        else:
            st.warning(alert)

with tabs[1]:
    st.subheader("Portfolio Input and Data Validation")
    st.write("Default sample holdings are loaded on startup. Uploading a CSV replaces the sample portfolio.")
    st.dataframe(holdings, use_container_width=True)
    st.write("Expected CSV columns: `Ticker`, `Name`, `Asset Class`, `Sector`, `Weight`.")
    st.write(f"Configured notional: **{fmt_currency(initial_value)}**")
    st.write(f"Selected benchmark: **{benchmark_name} ({benchmark_ticker})**")
    st.write(f"Risk-free rate: **{fmt_pct(annual_rf)}**")
    st.info("Market data is from yfinance for educational and portfolio demonstration purposes only. A production implementation would use governed licensed data.")

with tabs[2]:
    st.subheader("Position Contribution & Benchmark Comparison")
    st.info("Full Brinson allocation/selection attribution requires benchmark constituent exposures and is planned as an enterprise extension.")
    display_contrib = contribution_df.sort_values("Contribution Rank")
    st.dataframe(
        style_percent_table(
            display_contrib,
            ["Initial Weight", "Current Weight", "Holding Cumulative Return", "Contribution to Portfolio Return", "Relative Performance vs Benchmark"],
        ),
        use_container_width=True,
    )
    st.plotly_chart(
        bar_chart(display_contrib.sort_values("Contribution to Portfolio Return"), "Ticker", "Contribution to Portfolio Return", "Contribution by Position"),
        use_container_width=True,
    )
    sector_contrib = display_contrib.groupby("Sector", as_index=False)["Contribution to Portfolio Return"].sum()
    asset_contrib = display_contrib.groupby("Asset Class", as_index=False)["Contribution to Portfolio Return"].sum()
    left, right = st.columns(2)
    with left:
        st.plotly_chart(bar_chart(sector_contrib, "Sector", "Contribution to Portfolio Return", "Sector Contribution"), use_container_width=True)
    with right:
        st.plotly_chart(bar_chart(asset_contrib, "Asset Class", "Contribution to Portfolio Return", "Asset-Class Contribution"), use_container_width=True)
    contribution_sum = display_contrib["Contribution to Portfolio Return"].sum()
    recon_diff = contribution_sum - portfolio_total_return
    st.metric("Sum of Position Contributions", fmt_pct(contribution_sum))
    st.metric("Calculated Portfolio Return", fmt_pct(portfolio_total_return))
    st.metric("Reconciliation Difference", fmt_pct(recon_diff, 6))
    if abs(recon_diff) > 1e-8:
        st.warning("Contribution reconciliation exceeds tolerance before display rounding.")
    else:
        st.success("Contribution reconciliation passed within floating-point tolerance.")

with tabs[3]:
    st.subheader("Risk Analytics")
    st.dataframe(formatted_metric_frame(metrics), use_container_width=True, hide_index=True)
    left, right = st.columns(2)
    with left:
        fig = px.histogram(portfolio_returns, nbins=40, title="Daily Portfolio Returns Distribution", template="plotly_white")
        st.plotly_chart(fig, use_container_width=True)
        st.plotly_chart(line_chart({"Rolling Volatility": calculate_rolling_volatility(portfolio_returns, 30).dropna()}, "Rolling 30-Day Annualised Volatility", "Volatility"), use_container_width=True)
    with right:
        rolling_beta = calculate_rolling_beta(portfolio_returns, benchmark_returns, 60).dropna()
        if rolling_beta.empty:
            st.info("Rolling beta requires at least 60 aligned daily returns.")
        else:
            st.plotly_chart(line_chart({"Rolling Beta": rolling_beta}, "Rolling 60-Day Beta versus Benchmark", "Beta"), use_container_width=True)
        st.plotly_chart(line_chart({"Drawdown": drawdown_series(portfolio_value)}, "Drawdown", "Drawdown"), use_container_width=True)
    heatmap = px.imshow(correlation_matrix, text_auto=".2f", title="Holding Correlation Matrix", template="plotly_white", color_continuous_scale="RdBu", zmin=-1, zmax=1)
    st.plotly_chart(heatmap, use_container_width=True)
    risk_proxy = contribution_df.copy()
    holding_vol = holding_prices.pct_change().std() * np.sqrt(252)
    risk_proxy["Weighted Volatility Proxy"] = risk_proxy["Current Weight"] * risk_proxy["Ticker"].map(holding_vol)
    st.plotly_chart(bar_chart(risk_proxy, "Ticker", "Weighted Volatility Proxy", "Simple Risk Contribution Proxy"), use_container_width=True)
    st.caption("The risk proxy uses current weight multiplied by annualised holding volatility. It is a transparent demonstration metric, not marginal risk contribution.")
    for alert in alerts:
        if alert == "No configured risk alert threshold was breached.":
            st.success(alert)
        else:
            st.warning(alert)

with tabs[4]:
    st.subheader("Stress Testing")
    st.info("Scenario analysis applies user-defined deterministic shocks and is not a forecast or investment recommendation.")
    scenario_name = st.selectbox("Preset scenario", list(SCENARIOS.keys()) + ["Custom Scenario"])
    sectors = sorted(current_positions["Sector"].unique().tolist())
    tickers_for_custom = sorted(current_positions["Ticker"].unique().tolist())
    if scenario_name == "Custom Scenario":
        st.write("Enter shocks as percentages. Sector shocks apply unless a ticker-specific shock is also supplied.")
        custom_shocks: dict[str, float] = {}
        cols = st.columns(2)
        for idx, sector in enumerate(sectors):
            custom_shocks[sector] = cols[idx % 2].number_input(f"{sector} shock", value=0.0, step=1.0, key=f"sector_{sector}") / 100.0
        with st.expander("Optional ticker-specific shocks"):
            for ticker in tickers_for_custom:
                value = st.number_input(f"{ticker} shock", value=0.0, step=1.0, key=f"ticker_{ticker}") / 100.0
                if value != 0:
                    custom_shocks[ticker] = value
        scenario_results = apply_custom_scenario(current_positions, custom_shocks)
    else:
        preset = SCENARIOS[scenario_name].copy()
        editable = {}
        cols = st.columns(2)
        for idx, (key, value) in enumerate(preset.items()):
            editable[key] = cols[idx % 2].number_input(f"{key} shock", value=value * 100, step=1.0, key=f"preset_{key}") / 100.0
        scenario_results = apply_sector_scenario(current_positions, editable)
    scenario_summary = summarise_scenario_impact(scenario_results)
    cols = st.columns(3)
    with cols[0]:
        kpi_card("Estimated Portfolio Impact", fmt_currency(scenario_summary["Estimated Portfolio Impact"]), scenario_summary["Estimated Portfolio Impact"] >= 0)
    with cols[1]:
        kpi_card("Estimated Impact %", fmt_pct(scenario_summary["Estimated Portfolio Impact %"]), scenario_summary["Estimated Portfolio Impact %"] >= 0)
    with cols[2]:
        kpi_card("Stressed Portfolio Value", fmt_currency(scenario_summary["Estimated Stressed Portfolio Value"]))
    st.write(f"Largest downside contributor: **{scenario_summary['Largest Downside Contributor'].get('Ticker', 'N/A')}**")
    st.write(f"Best offsetting contributor: **{scenario_summary['Best Offsetting Contributor'].get('Ticker', 'N/A')}**")
    st.plotly_chart(bar_chart(scenario_results.sort_values("Stress Impact"), "Ticker", "Stress Impact", "Position Impact under Selected Scenario"), use_container_width=True)
    st.plotly_chart(bar_chart(scenario_summary["Sector Impact"], "Sector", "Stress Impact", "Sector-Level Stressed Impact"), use_container_width=True)

with tabs[5]:
    st.subheader("Rebalancing Review")
    st.info("Rebalancing outputs are mechanical allocation calculations for analyst review, not personal investment advice.")
    st.dataframe(
        style_percent_table(rebalancing, ["Current Weight", "Target Weight", "Weight Drift"], ["Current Value", "Target Value", "Trade Amount"]),
        use_container_width=True,
    )
    rb_chart = rebalancing[["Ticker", "Current Weight", "Target Weight"]].melt("Ticker", var_name="Weight Type", value_name="Weight")
    st.plotly_chart(bar_chart(rb_chart, "Ticker", "Weight", "Current versus Target Weights", "Weight Type"), use_container_width=True)
    before_max = rebalancing["Current Weight"].max()
    after_max = rebalancing["Target Weight"].max()
    st.write(f"Maximum single holding concentration before restoration: **{fmt_pct(before_max)}**")
    st.write(f"Maximum single holding concentration after restoring target weights: **{fmt_pct(after_max)}**")

with tabs[6]:
    st.subheader("Methodology and Governance")
    st.markdown(
        """
        - Buy-and-hold methodology converts initial target weights into starting notional allocations and derives units from start prices.
        - Active Return is Portfolio Total Return minus Benchmark Total Return. It is not labelled as alpha.
        - Annualised Jensen's Alpha is calculated separately from aligned daily returns using beta to benchmark and the selected risk-free rate.
        - Position contribution equals initial portfolio weight multiplied by holding total return.
        - yfinance data is used only for educational/project demonstration purposes.
        - Production deployment would require licensed governed market data, audit logging, benchmark constituent data, transaction history, and user access controls.
        - Full Brinson attribution is not claimed in this MVP because benchmark constituent exposures are not provided.
        """
    )

st.markdown(
    '<div class="footer">Axiom Portfolio Intelligence | Demonstration analytics platform | Data for educational and portfolio purposes only.</div>',
    unsafe_allow_html=True,
)
