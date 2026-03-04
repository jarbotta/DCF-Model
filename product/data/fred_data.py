"""
Module 2: FRED API Integration for Valuation
Students should USE this code, not rewrite from scratch.
"""

from fredapi import Fred
import pandas as pd
from datetime import datetime, timedelta
import os

class ValuationDataFromFRED:
    """
    Retrieve market data from FRED for valuation inputs.

    This demonstrates building on existing infrastructure
    rather than manually looking up rates.
    """

    # Key FRED series for valuation
    SERIES = {
        'risk_free_10y': 'DGS10',      # 10-Year Treasury
        'risk_free_30y': 'DGS30',      # 30-Year Treasury
        'risk_free_3m': 'DGS3MO',      # 3-Month Treasury
        'aaa_spread': 'BAMLC0A1CAAA',  # AAA Corporate Spread
        'bbb_spread': 'BAMLC0A4CBBB',  # BBB Corporate Spread
        'high_yield_spread': 'BAMLH0A0HYM2',  # High Yield Spread
        'gdp_growth': 'A191RL1Q225SBEA',  # Real GDP Growth
        'inflation': 'CPIAUCSL',       # CPI
    }

    def __init__(self, api_key: str = None):
        """Initialize with FRED API key."""
        self.api_key = api_key or os.environ.get('FRED_API_KEY')
        if not self.api_key:
            raise ValueError("FRED API key required. Set FRED_API_KEY environment variable.")
        self.fred = Fred(api_key=self.api_key)
        self._cache = {}

    def get_risk_free_rate(self, maturity: str = '10y') -> float:
        """
        Get current risk-free rate from Treasury yields.

        Args:
            maturity: '3m', '10y', or '30y'

        Returns:
            Risk-free rate as decimal (e.g., 0.045 for 4.5%)
        """
        series_map = {
            '3m': 'risk_free_3m',
            '10y': 'risk_free_10y',
            '30y': 'risk_free_30y'
        }

        series_key = series_map.get(maturity, 'risk_free_10y')
        series_id = self.SERIES[series_key]

        # Get last 30 days of data (in case of gaps)
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)

        data = self.fred.get_series(
            series_id,
            observation_start=start_date,
            observation_end=end_date
        )

        # Get most recent non-null value
        current_rate = data.dropna().iloc[-1]

        return current_rate / 100  # Convert percentage to decimal

    def get_credit_spread(self, rating: str = 'BBB') -> float:
        """
        Get current credit spread for cost of debt calculation.

        Args:
            rating: 'AAA', 'BBB', or 'HY' (high yield)

        Returns:
            Credit spread as decimal
        """
        series_map = {
            'AAA': 'aaa_spread',
            'BBB': 'bbb_spread',
            'HY': 'high_yield_spread'
        }

        series_key = series_map.get(rating.upper(), 'bbb_spread')
        series_id = self.SERIES[series_key]

        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)

        data = self.fred.get_series(
            series_id,
            observation_start=start_date,
            observation_end=end_date
        )

        current_spread = data.dropna().iloc[-1]

        return current_spread / 100

    def get_cost_of_debt(self, credit_rating: str = 'BBB') -> float:
        """
        Calculate cost of debt as risk-free + credit spread.

        Args:
            credit_rating: Company's credit rating

        Returns:
            Pre-tax cost of debt as decimal
        """
        rf = self.get_risk_free_rate('10y')
        spread = self.get_credit_spread(credit_rating)

        return rf + spread

    def get_long_term_growth_benchmark(self) -> float:
        """
        Get long-term GDP growth as terminal growth rate benchmark.

        Terminal growth should not exceed long-term GDP growth.

        Returns:
            Average real GDP growth rate (last 10 years)
        """
        end_date = datetime.now()
        start_date = end_date - timedelta(days=365*10)

        data = self.fred.get_series(
            self.SERIES['gdp_growth'],
            observation_start=start_date,
            observation_end=end_date
        )

        avg_growth = data.dropna().mean()

        return avg_growth / 100

    def get_wacc_inputs(self) -> dict:
        """
        Get all FRED-sourced inputs needed for WACC calculation.

        Returns:
            Dictionary with risk-free rate, spreads, and GDP growth
        """
        return {
            'risk_free_rate_10y': self.get_risk_free_rate('10y'),
            'risk_free_rate_30y': self.get_risk_free_rate('30y'),
            'aaa_spread': self.get_credit_spread('AAA'),
            'bbb_spread': self.get_credit_spread('BBB'),
            'high_yield_spread': self.get_credit_spread('HY'),
            'gdp_growth_avg': self.get_long_term_growth_benchmark(),
            'retrieval_date': datetime.now().strftime('%Y-%m-%d')
        }


# Example usage
if __name__ == "__main__":
    # Initialize (requires FRED_API_KEY environment variable)
    fred_data = ValuationDataFromFRED()

    # Get all WACC inputs
    inputs = fred_data.get_wacc_inputs()

    print("WACC Inputs from FRED:")
    print("-" * 40)
    for key, value in inputs.items():
        if isinstance(value, float):
            print(f"  {key}: {value:.2%}")
        else:
            print(f"  {key}: {value}")