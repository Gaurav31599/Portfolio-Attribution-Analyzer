import numpy as np
import pandas as pd

from src.risk_engine import (
    calculate_information_ratio,
    calculate_max_drawdown,
    calculate_tracking_error,
)


def test_max_drawdown_known_series():
    values = pd.Series([100, 120, 90, 95, 80, 130])
    assert np.isclose(calculate_max_drawdown(values), -1 / 3)


def test_tracking_error_and_information_ratio_on_aligned_returns():
    portfolio = pd.Series([0.01, 0.02, -0.01, 0.015], index=pd.date_range("2024-01-01", periods=4))
    benchmark = pd.Series([0.005, 0.01, -0.005, 0.010], index=pd.date_range("2024-01-01", periods=4))
    tracking_error = calculate_tracking_error(portfolio, benchmark)
    information_ratio = calculate_information_ratio(portfolio, benchmark)
    assert tracking_error > 0
    assert np.isfinite(information_ratio)
