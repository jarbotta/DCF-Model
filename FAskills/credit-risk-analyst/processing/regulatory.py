"""
Regulatory Risk Engine (SA-CCR & Basel Proxy)
Estimates regulatory capital impact and counterparty risk.
"""

from dataclasses import dataclass
from typing import Dict, Any, List

@dataclass
class RegulatoryMetrics:
    cet1_ratio_proxy: float
    leverage_ratio: float
    sa_ccr_exposure_proxy: float
    g_sib_bracket: int
    interpretation: str

def calculate_regulatory_metrics(
    total_equity: float,
    total_assets: float,
    total_debt: float,
    cash: float,
    derivatives_notional: float = 0.0, # Often not in basic API, will need 10-K parsing or proxy
    rwa_proxy_factor: float = 0.8  # RWA usually ~80% of assets for banks, lower for corporates
) -> RegulatoryMetrics:
    """
    Estimate Basel III / IV capital ratios.
    For non-banks, this serves as a "Shadow Credit Rating" input.
    """
    
    # 1. CET1 Proxy (Common Equity Tier 1)
    # For corporates: Equity / Risk Adjusted Assets (proxy)
    # RWA Proxy:
    # - Cash: 0% weight
    # - PPE/Inventory/Receivables: 100% weight
    rwa = (total_assets - cash) * 1.0 + (cash * 0.0)
    
    cet1_proxy = total_equity / rwa if rwa > 0 else 0
    
    # 2. Leverage Ratio (Tier 1 Capital / Total Exposure)
    # Simplified: Equity / Assets
    lev_ratio = total_equity / total_assets if total_assets > 0 else 0
    
    # 3. SA-CCR Proxy (Counterparty Credit Risk)
    # EAD = 1.4 * (RC + PFE)
    # We lack detailed derivative netting sets, so we use a volatility proxy
    # Volatility Proxy: Higher volatility = Higher PFE
    sa_ccr_proxy = 0.0
    if derivatives_notional > 0:
        # Assume standard 1.4 alpha and rough PFE add-on
        replacement_cost = 0 # Assume at market
        pfe = derivatives_notional * 0.05 # 5% add-on
        sa_ccr_proxy = 1.4 * (replacement_cost + pfe)
        
    # Interpretation
    interp = "Adequate Capital"
    if cet1_proxy < 0.045: # Basel min
        interp = "CRITICAL: Capital below regulatory minimums"
    elif cet1_proxy < 0.10:
        interp = "Weak Capital Structure"
    elif cet1_proxy > 0.20:
        interp = "Fortress Balance Sheet"
        
    return RegulatoryMetrics(
        cet1_ratio_proxy=cet1_proxy,
        leverage_ratio=lev_ratio,
        sa_ccr_exposure_proxy=sa_ccr_proxy,
        g_sib_bracket=0, # Placeholder
        interpretation=interp
    )
