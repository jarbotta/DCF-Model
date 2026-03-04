"""
Module 2: DCF Valuation Model
Built on Damodaran methodology + FRED data + OpenBB fundamentals.
"""

import pandas as pd
import numpy as np

class DamodaranDCF:
    """
    DCF valuation model following Damodaran methodology.

    Students should EXTEND this class, not rewrite from scratch.
    """

    def __init__(self, ticker: str):
        """
        Initialize DCF model for a company.

        Args:
            ticker: Stock symbol
        """
        self.ticker = ticker.upper()

    def get_historical_revenue_cagr(self, revenues: list) -> float:
        """Calculate historical revenue CAGR."""
        if not revenues or len(revenues) < 2:
            return 0.05  # Default

        # CAGR = (End/Start)^(1/n) - 1
        start = revenues[-1]  # Oldest
        end = revenues[0]     # Most recent
        n = len(revenues) - 1

        if start <= 0:
            return 0.05

        cagr = (end / start) ** (1/n) - 1
        return cagr



    def project_revenue(self, base_revenue: float, growth_rates: list) -> list:
        """
        Project future revenue based on growth rates.

        Args:
            base_revenue: Starting revenue (most recent year)
            growth_rates: List of growth rates for projection years

        Returns:
            List of projected revenues
        """
        revenues: list[float] = [base_revenue]
        for rate in growth_rates:
            revenues.append(revenues[-1] * (1 + rate))
        
        # Return only the future projections
        return [r for i, r in enumerate(revenues) if i > 0]

    def calculate_fcff(self, revenue: float, ebit_margin: float,
                       tax_rate: float, reinvestment_rate: float) -> float:
        """
        Calculate Free Cash Flow to Firm (FCFF).

        FCFF = EBIT × (1 - t) - Reinvestment
        Reinvestment = Reinvestment Rate × EBIT × (1 - t)

        Args:
            revenue: Revenue for the year
            ebit_margin: EBIT / Revenue
            tax_rate: Corporate tax rate
            reinvestment_rate: Reinvestment / NOPAT

        Returns:
            FCFF for the year
        """
        ebit = revenue * ebit_margin
        nopat = ebit * (1 - tax_rate)
        reinvestment = nopat * reinvestment_rate
        fcff = nopat - reinvestment

        return fcff

    def calculate_wacc(self, risk_free: float, beta: float,
                       market_premium: float, cost_of_debt: float,
                       tax_rate: float, debt_ratio: float) -> float:
        """
        Calculate Weighted Average Cost of Capital.

        Args:
            risk_free: Risk-free rate (from FRED)
            beta: Company or industry beta
            market_premium: Equity risk premium (~5.5%)
            cost_of_debt: Pre-tax cost of debt
            tax_rate: Corporate tax rate
            debt_ratio: D / (D + E)

        Returns:
            WACC as decimal
        """
        # Cost of equity via CAPM
        cost_of_equity = risk_free + beta * market_premium

        # Equity ratio
        equity_ratio = 1 - debt_ratio

        # WACC
        wacc = (equity_ratio * cost_of_equity +
                debt_ratio * cost_of_debt * (1 - tax_rate))

        return wacc

    def calculate_terminal_value(self, final_fcff: float, wacc: float,
                                  terminal_growth: float) -> float:
        """
        Calculate terminal value using perpetuity growth method.

        TV = FCFF × (1 + g) / (WACC - g)

        Args:
            final_fcff: FCFF in final projection year
            wacc: Weighted Average Cost of Capital
            terminal_growth: Long-term growth rate (should be <= GDP growth)

        Returns:
            Terminal value
        """
        if wacc <= terminal_growth:
            raise ValueError(
                f"WACC ({wacc:.2%}) must be greater than terminal growth ({terminal_growth:.2%})"
            )

        tv = final_fcff * (1 + terminal_growth) / (wacc - terminal_growth)
        return tv

    def run_dcf(self, assumptions: dict) -> dict:
        """
        Run complete DCF valuation.

        Args:
            assumptions: Dictionary with:
                - revenue_growth_rates: List of growth rates for projection years
                - ebit_margin: EBIT / Revenue
                - tax_rate: Corporate tax rate
                - reinvestment_rate: Reinvestment / NOPAT
                - beta: Company beta
                - market_premium: Equity risk premium
                - cost_of_debt: Pre-tax cost of debt
                - debt_ratio: D / (D + E)
                - terminal_growth: Long-term growth rate
                - shares_outstanding: Number of shares

        Returns:
            Dictionary with valuation results
        """
        # Get inputs
        base_revenue = assumptions.get('base_revenue')
        if base_revenue is None:
            raise ValueError("base_revenue is missing from assumptions.")
        
        shares = assumptions.get('shares_outstanding', 0)
        if shares <= 0:
            raise ValueError("shares_outstanding must be a positive number.")

        net_debt = assumptions.get('net_debt', 0)
        risk_free = assumptions["risk_free"]

        # Project revenues
        projected_revenues = self.project_revenue(
            base_revenue,
            assumptions['revenue_growth_rates']
        )

        # Calculate FCFF for each year
        fcffs = []
        for rev in projected_revenues:
            fcff = self.calculate_fcff(
                rev,
                assumptions['ebit_margin'],
                assumptions['tax_rate'],
                assumptions['reinvestment_rate']
            )
            fcffs.append(fcff)

        # Calculate WACC
        wacc = self.calculate_wacc(
            risk_free,
            assumptions['beta'],
            assumptions['market_premium'],
            assumptions['cost_of_debt'],
            assumptions['tax_rate'],
            assumptions['debt_ratio']
        )

        # Calculate terminal value
        terminal_value = self.calculate_terminal_value(
            fcffs[-1],
            wacc,
            assumptions['terminal_growth']
        )

        # Discount cash flows
        years = len(fcffs)
        pv_fcffs = []
        for i, fcff in enumerate(fcffs):
            pv = fcff / ((1 + wacc) ** (i + 1))
            pv_fcffs.append(pv)

        # Discount terminal value
        pv_terminal = terminal_value / ((1 + wacc) ** years)

        # Enterprise value
        enterprise_value = sum(pv_fcffs) + pv_terminal

        # Equity value and per share
        equity_value = enterprise_value - net_debt
        per_share_value = equity_value / shares

        return {
            'ticker': self.ticker,
            'risk_free_rate': risk_free,
            'wacc': wacc,
            'projected_revenues': projected_revenues,
            'fcffs': fcffs,
            'pv_fcffs': pv_fcffs,
            'terminal_value': terminal_value,
            'pv_terminal': pv_terminal,
            'sum_pv_fcff': sum(pv_fcffs),
            'enterprise_value': enterprise_value,
            'net_debt': net_debt,
            'equity_value': equity_value,
            'shares_outstanding': assumptions['shares_outstanding'],
            'per_share_value': per_share_value,
            'terminal_value_pct': pv_terminal / enterprise_value
        }


# Example usage
if __name__ == "__main__":
    # Initialize model
    dcf = DamodaranDCF("AAPL")

    # Define assumptions
    assumptions = {
        'revenue_growth_rates': [0.05, 0.05, 0.04, 0.03, 0.02],  # 5-year projection
        'ebit_margin': 0.30,          # 30% EBIT margin
        'tax_rate': 0.21,             # 21% tax rate
        'reinvestment_rate': 0.30,    # 30% reinvestment
        'beta': 1.2,                  # Beta
        'market_premium': 0.055,      # 5.5% market risk premium
        'risk_free': 0.045,           # 4.5% treasury
        'cost_of_debt': 0.05,         # 5% pre-tax cost of debt
        'debt_ratio': 0.15,           # 15% debt ratio
        'terminal_growth': 0.02,      # 2% terminal growth
        'base_revenue': 394_000_000_000,
        'net_debt': 50_000_000_000,
        'shares_outstanding': 15_000_000_000  # 15B shares
    }

    # Run valuation
    result = dcf.run_dcf(assumptions)

    # Print results
    print(f"\n=== DCF Valuation: {result['ticker']} ===")
    print(f"Risk-Free Rate: {result['risk_free_rate']:.2%}")
    print(f"WACC: {result['wacc']:.2%}")
    print(f"Enterprise Value: ${result['enterprise_value']:,.0f}")
    print(f"Net Debt: ${result['net_debt']:,.0f}")
    print(f"Equity Value: ${result['equity_value']:,.0f}")
    print(f"Per Share Value: ${result['per_share_value']:.2f}")
    print(f"Terminal Value %: {result['terminal_value_pct']:.1%}")