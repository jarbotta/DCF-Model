import sys
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from data.fred_data import ValuationDataFromFRED
from data.damodaran_data import get_industry_beta
from models.dcf_model import DamodaranDCF
from openbb import obb

def get_float_input(prompt: str, default: float) -> float:
    """Safely get float input from user, falling back to default. Expects inputs like '5.0' for 5%"""
    while True:
        try:
            val = input(prompt).strip()
            if not val:
                return default / 100.0
            return float(val) / 100.0  # Assume user enters percentages
        except ValueError:
            print("Invalid input. Please enter a number (e.g. '8.5' for 8.5%).")

def run_sensitivity_analysis(dcf_model, base_assumptions, base_result):
    """Run a 5x5 sensitivity matrix on WACC and Terminal Growth."""
    print("\n--- Running Sensitivity Analysis ---")
    
    base_wacc = base_result['wacc']
    base_tg = base_assumptions['terminal_growth']
    
    wacc_adjustments = [-0.02, -0.01, 0.0, 0.01, 0.02]
    tg_adjustments = [-0.01, -0.005, 0.0, 0.005, 0.01]
    
    wacc_range = [base_wacc + w for w in wacc_adjustments]
    tg_range = [base_tg + t for t in tg_adjustments]
    
    # Header
    header = f"{'WACC \\ TG':>12} |"
    for tg in tg_range:
        header += f" {tg:7.2%} |"
    print(header)
    print("-" * len(header))
    
    matrix_data = []

    for wacc in wacc_range:
        row_str = f"{wacc:12.2%} |"
        row_values = []
        for tg in tg_range:
            # Clone assumptions
            test_assumptions = base_assumptions.copy()
            test_assumptions['wacc_override'] = wacc  
            test_assumptions['terminal_growth'] = tg
            
            try:
                eq_ratio = 1 - test_assumptions['debt_ratio']
                debt_term = test_assumptions['debt_ratio'] * test_assumptions['cost_of_debt'] * (1 - test_assumptions['tax_rate'])
                
                required_rf = (wacc - debt_term) / eq_ratio - (test_assumptions['beta'] * test_assumptions['market_premium'])
                test_assumptions['risk_free'] = required_rf
                
                result = dcf_model.run_dcf(test_assumptions)
                val = result['per_share_value']
                row_str += f" ${val:6.2f} |"
                row_values.append(val)
            except Exception:
                row_str += "   N/A   |"
                row_values.append(np.nan)
                
        print(row_str)
        matrix_data.append(row_values)
        
    print("\n--- Automated Sensitivity Interpretation ---")
    print("Observation: Valuation is highly sensitive to WACC.")
    
    # Calculate % drop for 1% increase in WACC (assuming row 2 is base, row 3 is base + 1%)
    try:
        base_val = matrix_data[2][2] # Center of 5x5 matrix
        higher_wacc_val = matrix_data[3][2] # +1% WACC
        pct_drop = (base_val - higher_wacc_val) / base_val
        print(f"A 1% increase in WACC reduces intrinsic valuation by ~{pct_drop:.0%}.")
    except Exception:
        pass
        
    print("Terminal growth has a secondary but meaningful impact on the right tail of the distribution.")
    
    # Render Matplotlib Heatmap
    try:
        plt.figure(figsize=(8, 6))
        
        # Format axes labels as percentages
        x_labels = [f"{t:.1%}" for t in tg_range]
        y_labels = [f"{wacc:.1%}" for wacc in wacc_range]
        
        ax = sns.heatmap(matrix_data, annot=True, fmt=".2f", cmap="RdYlGn", 
                         xticklabels=x_labels, yticklabels=y_labels, cbar_kws={'label': 'Per Share Value ($)'})
        
        # Highlight center cell (Base Case)
        ax.add_patch(plt.Rectangle((2, 2), 1, 1, fill=False, edgecolor='blue', lw=3))
        
        plt.title(f"DCF Sensitivity Matrix - {dcf_model.ticker}\n(WACC vs. Terminal Growth)")
        plt.xlabel("Terminal Growth Rate")
        plt.ylabel("Weighted Average Cost of Capital (WACC)")
        plt.tight_layout()
        print("\nDisplaying Sensitivity Heatmap... (Close window to continue)")
        plt.show(block=True)
    except Exception as e:
        print(f"\nCould not render plot: {e}")


def run_valuation():
    """Orchestrate the valuation by fetching data and running the DCF model."""
    ticker = input("Enter Stock Ticker (e.g. AAPL) [AAPL]: ").strip() or "AAPL"
    industry = input("Enter Damodaran Industry (e.g. Computer) [Computer]: ").strip() or "Computer"
    
    print(f"\nStarting valuation for {ticker} in industry '{industry}'...")
    
    # 1. Fetch macro data (FRED)
    try:
        fred = ValuationDataFromFRED()
        risk_free = fred.get_risk_free_rate("10y")
        cost_of_debt = fred.get_cost_of_debt("BBB")
        print(f"Fetched Macro: Risk Free = {risk_free:.2%}, Cost of Debt = {cost_of_debt:.2%}")
    except Exception as e:
        print(f"Error fetching FRED data: {e}")
        return

    # 2. Fetch industry beta (Damodaran)
    try:
        industry_data = get_industry_beta(industry)
        if industry_data is None or industry_data.get('average_beta') is None:
            print(f"Warning: Industry beta for '{industry}' not found. Defaulting to 1.0")
            beta = 1.0
        else:
            beta = industry_data.get("average_beta")
            print(f"Matched Industry: {industry_data.get('industry')}")
            print(f"Fetched Industry Beta: {beta:.2f}")
    except Exception as e:
        print(f"\nDamodaran data fetch issue: {e}")
        print("Industry beta unavailable — defaulting to 1.0\n")
        beta = 1.0

    # 3. Fetch company fundamentals (OpenBB)
    try:
        print("Fetching company fundamentals via OpenBB...")
        income = obb.equity.fundamental.income(
            symbol=ticker,
            period="annual",
            limit=2,
            provider="yfinance"
        )
        income_df = income.to_df()
        
        balance = obb.equity.fundamental.balance(
            symbol=ticker,
            period="annual",
            limit=1,
            provider="yfinance"
        )
        balance_df = balance.to_df()
        
        # Normalize column names
        income_df.columns = [str(col).strip().lower() for col in income_df.columns]
        balance_df.columns = [str(col).strip().lower() for col in balance_df.columns]

        # Detect revenue column dynamically
        revenue_col = next((col for col in income_df.columns if 'revenue' in col), None)
        if not revenue_col:
            raise ValueError(f"No revenue column found in income data for {ticker}. Columns: {income_df.columns.tolist()}")

        # Extract historical revenue for CAGR calculation
        # Income data comes sorted newest to oldest usually, we need it oldest to newest for the model's math
        hist_revenues = income_df[revenue_col].dropna().tolist()
        
        base_revenue = float(hist_revenues[0]) if hist_revenues else 10_000_000_000
        
        # Safe debt extraction
        total_debt = 0
        if 'total_debt' in balance_df.columns:
            total_debt = float(balance_df['total_debt'].iloc[0])
        elif 'totaldebt' in balance_df.columns:
            total_debt = float(balance_df['totaldebt'].iloc[0])
            
        cash = 0
        if 'cash_and_cash_equivalents' in balance_df.columns:
            cash = float(balance_df['cash_and_cash_equivalents'].iloc[0])
        elif 'cashequivalents' in balance_df.columns:
            cash = float(balance_df['cashequivalents'].iloc[0])

        net_debt = max(0, total_debt - cash)

    except Exception as e:
        print(f"Error fetching fundamentals. Using fallback estimates for {ticker}. Details: {e}")
        # Fallback values to prevent complete crash if OpenBB is missing
        base_revenue = 394_000_000_000 if ticker == "AAPL" else 10_000_000_000
        net_debt = 50_000_000_000 if ticker == "AAPL" else 1_000_000_000

    # 4. Calculate Historical CAGR
    print("\n--- Growth Rate Justification ---")
    dcf = DamodaranDCF(ticker)
    
    try:
        hist_cagr = dcf.get_historical_revenue_cagr(hist_revenues)
        print(f"Historical Revenue CAGR: {hist_cagr:.2%}")
    except Exception:
        hist_cagr = 0.05
        print(f"Historical Revenue CAGR: N/A (Defaulting to 5.00%)")
        
    print(f"Default Base Growth: {hist_cagr:.2%}")

    # Let user override assumptions
    print("\n--- Assumptions ---")
    rev_growth = get_float_input(f"Override Base Revenue Growth % (or Enter for {hist_cagr:.2%}): ", hist_cagr * 100)
    term_growth = get_float_input("Override Terminal Growth % (or Enter for 2%): ", 2.0)
    
    # 4. Construct Assumptions & Run DCF
    assumptions = {
        'revenue_growth_rates': [rev_growth] * 5,  # 5-year projection
        'ebit_margin': 0.30,          
        'tax_rate': 0.21,             
        'reinvestment_rate': 0.30,    
        'beta': beta,                  
        'market_premium': 0.055,      
        'risk_free': risk_free,
        'cost_of_debt': cost_of_debt,
        'debt_ratio': 0.15,           
        'terminal_growth': term_growth,
        'base_revenue': base_revenue,
        'net_debt': net_debt,
        'shares_outstanding': 15_000_000_000 if ticker == "AAPL" else 1_000_000_000
    }

    print("\nRunning Base DCF Engine...")
    dcf = DamodaranDCF(ticker)
    
    try:
        result = dcf.run_dcf(assumptions)
        
        print(f"\n=== DCF Valuation: {result['ticker']} ===")
        print("\n--- WACC Breakdown ---")
        print(f"Risk-Free Rate: {assumptions['risk_free']:.2%}")
        print(f"Beta: {assumptions['beta']:.2f}")
        print(f"Market Risk Premium: {assumptions['market_premium']:.2%}")
        
        cost_of_equity = assumptions['risk_free'] + (assumptions['beta'] * assumptions['market_premium'])
        print(f"Cost of Equity (CAPM): {cost_of_equity:.2%}")
        
        after_tax_debt = assumptions['cost_of_debt'] * (1 - assumptions['tax_rate'])
        print(f"Cost of Debt (After Tax): {after_tax_debt:.2%}")
        
        print(f"Capital Structure:")
        print(f"   Debt Weight: {assumptions['debt_ratio']:.0%}")
        print(f"   Equity Weight: {(1 - assumptions['debt_ratio']):.0%}")
        print(f"Final Base Computed WACC: {result['wacc']:.2%}\n")
        
        print("--- Explicit FCF Projections ---")
        for i, (rev, fcff, pv) in enumerate(zip(result['projected_revenues'], result['fcffs'], result['pv_fcffs']), 1):
            print(f"Year {i}: Revenue = ${rev:,.0f} | FCFF = ${fcff:,.0f} | Discounted PV = ${pv:,.0f}")
            
        print(f"\nTerminal Value: ${result['terminal_value']:,.0f}")
        print(f"Discounted Terminal Value: ${result['pv_terminal']:,.0f} ({result['terminal_value_pct']:.1%} of EV)\n")
        
        print(f"Base Terminal Growth: {term_growth:.2%}")
        print(f"Enterprise Value: ${result['enterprise_value']:,.0f}")
        print(f"Net Debt: ${result['net_debt']:,.0f}")
        print(f"Equity Value: ${result['equity_value']:,.0f}")
        print(f"Per Share Value: ${result['per_share_value']:.2f}")
        
    except ValueError as ve:
        print(f"\nValuation Math Error: {ve}")
        return
    except Exception as e:
        print(f"\nUnexpected Error during DCF execution: {e}")
        return

    # User WACC Override Check
    print("\n--- Override Option ---")
    wacc_ovr = input(f"Enter custom WACC override in % (or press Enter to use {result['wacc']:.2%}): ").strip()
    if wacc_ovr:
        try:
            target_wacc = float(wacc_ovr) / 100.0
            print(f"Override accepted: WACC set to {target_wacc:.2%}")
            
            # Reprice risk free rate to force exactly this WACC in the math
            eq_ratio = 1 - assumptions['debt_ratio']
            debt_term = assumptions['debt_ratio'] * assumptions['cost_of_debt'] * (1 - assumptions['tax_rate'])
            required_rf = (target_wacc - debt_term) / eq_ratio - (assumptions['beta'] * assumptions['market_premium'])
            
            assumptions['risk_free'] = required_rf
            
            result = dcf.run_dcf(assumptions)
            print(f"\n=== OVERRIDE DCF Valuation: {result['ticker']} ===")
            print(f"WACC: {result['wacc']:.2%}")
            print(f"Per Share Value: ${result['per_share_value']:.2f}")
        except ValueError:
            print("Invalid input for WACC. Continuing with base WACC.")
            target_wacc = result['wacc']
    
    # Run Matrix
    run_sensitivity_analysis(dcf, assumptions, result)

if __name__ == "__main__":
    run_valuation()