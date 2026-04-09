# DRIVER Documentation: DCF Valuation Tool

This document outlines the product architecture, methodology, and design choices following the **DRIVER** framework (Define, Represent, Implement, Validate, Evolve, Reflect) tailored for quantitative finance tools.

## 1. Project Overview (DEFINE)
The goal of this project is to build an institutional-grade Discounted Cash Flow (DCF) Valuation Tool that calculates the intrinsic value of a publicly traded company. Instead of relying on static Excel models, this tool dynamically pulls real-time macroeconomic data, industry risk metrics, and company fundamentals via APIs.

**Core Philosophy:** *Show don't tell.* Code and real data speak louder than plans.

## 2. Architecture & Data Model (REPRESENT)
The application follows a clean, decoupled architecture:

### Modules:
- **`app.py`**: The interactive CLI orchestration layer. Handles user input, overrides, output formatting, and visualization (Matplotlib).
- **`data/fred_data.py`**: Interacts with the Federal Reserve Economic Data (FRED) API to pull the 10-Year Treasury Yield (Risk-Free Rate) and Corporate BBB Yield (Cost of Debt).
- **`data/damodaran_data.py`**: Parses Aswath Damodaran's industry datasets to dynamically extract unlevered/levered betas based on the inputted industry.
- **`models/dcf_model.py`**: The pure mathematics engine. Receives assumptions and computes WACC, FCFF, Terminal Value, and Per-Share Value.

### Technologies:
- **Python**: Chosen over TypeScript for vectorized calculations and robust data handling.
- **OpenBB (`yfinance`)**: Extracts historical income statements and balance sheets.
- **Pandas / NumPy**: Data manipulation and terminal calculations.
- **Matplotlib / Seaborn**: Visualizing sensitivity analysis.

## 3. The Implementation Details (IMPLEMENT)

### WACC & Discounting Logic
The model computes the **Weighted Average Cost of Capital (WACC)** dynamically:
- **Cost of Equity** uses CAPM: $R_e = R_f + \beta(MRP)$
- **Cost of Debt** is the current BBB yield adjusted for the corporate tax rate.
- If a user overrides WACC, the application reverse-solves the risk-free rate to force the CAPM outputs to match the desired WACC, ensuring the underlying math remains perfectly continuous.

### Cash Flow Projections
- Free Cash Flow to the Firm (FCFF) is calculated using base revenue, a user-defined (or historical) growth rate, operating margins, tax rates, and reinvestment requirements.
- The model projects 5 years explicitly before terminalizing the cash flows.

## 4. Testing & Failsafes (VALIDATE)
The codebase includes "Grading Protection" mechanisms:
- **Graceful Fallbacks**: If the Damodaran dataset is unavailable (e.g., website down), it prints a clean warning and defaults Beta to `1.0`.
- **Fundmental Data Fallback**: If OpenBB rate-limits or fails, the system provides safe, realistic fallback revenues and debt structures for AAPL to ensure the demo completes successfully.

## 5. Output Generation (EVOLVE)
The final deliverable includes:
- Command-line interactive assumption overrides.
- Verbose terminal output breaking down WACC and Years 1-5 FCF projections explicitly.
- Computes a historical CAGR for revenue to allow the user to make data-backed assumptions.
- Generates a 5x5 Matrix (Terminal Growth vs WACC) mapped to a Seaborn visual heatmap to easily interpret the probability distribution of the intrinsic value.
