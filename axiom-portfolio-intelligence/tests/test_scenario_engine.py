import numpy as np
import pandas as pd

from src.scenario_engine import apply_sector_scenario, summarise_scenario_impact


def test_stress_scenario_impact_equals_weighted_shock_effect():
    positions = pd.DataFrame(
        {
            "Ticker": ["AAA", "BBB"],
            "Sector": ["Technology", "Gold"],
            "Asset Class": ["Equity", "Commodity ETF"],
            "Current Value": [60_000.0, 40_000.0],
        }
    )
    results = apply_sector_scenario(positions, {"Technology": -0.10, "Gold": 0.05})
    summary = summarise_scenario_impact(results)
    assert np.isclose(summary["Estimated Portfolio Impact"], -4_000.0)
    assert np.isclose(summary["Estimated Portfolio Impact %"], -0.04)
