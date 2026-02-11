"""
Stress Testing Module for Credit Risk Analysis
Simulates financial resilience under adverse economic scenarios.
"""

from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional

@dataclass
class StressScenario:
    name: str
    revenue_shock: float      # e.g., -0.10 for 10% decline
    margin_shock: float       # e.g., -0.05 for 500bps decline
    interest_rate_shock: float # e.g., +0.02 for 200bps increase
    description: str

@dataclass
class StressResult:
    scenario: str
    projected_revenue: float
    projected_ebitda: float
    projected_interest_expense: float
    projected_interest_coverage: float
    projected_leverage: float
    is_breached: bool
    breach_details: List[str]

def run_stress_test(
    current_revenue: float,
    current_ebitda: float,
    current_operating_income: float,
    current_interest_expense: float,
    total_debt: float,
    cash: float,
    variable_cost_ratio: float = 0.6  # Assumption: 60% of costs are variable
) -> List[StressResult]:
    """
    Run standard stress tests: Base, Adverse, Severely Adverse.
    """
    
    # Define Scenarios
    scenarios = [
        StressScenario(
            name="Base Case",
            revenue_shock=0.0,
            margin_shock=0.0,
            interest_rate_shock=0.0,
            description="Current trajectory"
        ),
        StressScenario(
            name="Adverse Scenario",
            revenue_shock=-0.10,          # Revenue down 10%
            margin_shock=-0.02,           # Margin compresses 200bps
            interest_rate_shock=0.01,     # Rates up 100bps
            description="Mild recession with inflation"
        ),
        StressScenario(
            name="Severely Adverse",
            revenue_shock=-0.25,          # Revenue down 25%
            margin_shock=-0.05,           # Margin compresses 500bps
            interest_rate_shock=0.025,    # Rates up 250bps
            description="Deep recession + stagflation (DFAST proxy)"
        )
    ]
    
    results = []
    
    # Current implies implied interest rate
    implied_rate = current_interest_expense / total_debt if total_debt > 0 else 0.0
    
    for scen in scenarios:
        # 1. Shock Revenue
        proj_rev = current_revenue * (1 + scen.revenue_shock)
        
        # 2. Shock EBITDA
        # EBITDA impact = Revenue decline impact + Margin compression
        # Simple model: EBITDA Margin = (EBITDA / Revenue) + margin_shock
        current_margin = current_ebitda / current_revenue if current_revenue > 0 else 0
        proj_margin = max(0.0, current_margin + scen.margin_shock)
        proj_ebitda = proj_rev * proj_margin
        
        # 3. Shock Interest Expense
        # Assume 50% of debt is floating or needs refinancing
        floating_portion = 0.5 
        new_rate = implied_rate + scen.interest_rate_shock
        proj_interest = (total_debt * (1 - floating_portion) * implied_rate) + \
                        (total_debt * floating_portion * new_rate)
        
        # 4. Calculate Ratios
        proj_coverage = proj_ebitda / proj_interest if proj_interest > 0 else 999.0
        
        net_debt = total_debt - cash
        # If cash burn is severe, cash might decrease, but let's keep it simple for now
        proj_leverage = net_debt / proj_ebitda if proj_ebitda > 0 else 999.0
        
        # Check breaches
        breaches = []
        if proj_coverage < 1.5:
            breaches.append(f"Interest Coverage < 1.5x ({proj_coverage:.2f}x)")
        if proj_leverage > 4.0:
            breaches.append(f"Leverage > 4.0x ({proj_leverage:.2f}x)")
        if proj_ebitda < 0:
            breaches.append(f"EBITDA negative (${proj_ebitda/1e9:.2f}B)")
            
        results.append(StressResult(
            scenario=scen.name,
            projected_revenue=proj_rev,
            projected_ebitda=proj_ebitda,
            projected_interest_expense=proj_interest,
            projected_interest_coverage=proj_coverage,
            projected_leverage=proj_leverage,
            is_breached=len(breaches) > 0,
            breach_details=breaches
        ))
        
    return results
