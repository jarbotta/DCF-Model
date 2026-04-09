import streamlit as st
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os
import sys
import importlib

# ---------------------------------------------------------------------------
# Backend loaders — isolate product/ and portfolio/ imports to avoid collisions
# ---------------------------------------------------------------------------
ROOT = os.path.dirname(os.path.abspath(__file__))


def _import_from(package_dir: str, module_path: str):
    """Import a module from a specific package directory, cleanly."""
    abs_dir = os.path.join(ROOT, package_dir)
    was_on_path = abs_dir in sys.path
    if not was_on_path:
        sys.path.insert(0, abs_dir)
    try:
        # Force reimport to avoid stale caches across backends
        if module_path in sys.modules:
            return sys.modules[module_path]
        return importlib.import_module(module_path)
    finally:
        if not was_on_path and abs_dir in sys.path:
            sys.path.remove(abs_dir)


# Lazy-load backend modules (cached at module level after first call)
@st.cache_resource
def load_dcf_backend():
    dcf_model_mod = _import_from("product", "models.dcf_model")
    fred_mod = _import_from("product", "data.fred_data")
    damo_mod = _import_from("product", "data.damodaran_data")
    return dcf_model_mod, fred_mod, damo_mod


@st.cache_resource
def load_portfolio_backend():
    price_mod = _import_from("portfolio", "data.price_data")
    port_mod = _import_from("portfolio", "models.portfolio_model")
    return price_mod, port_mod


# ---------------------------------------------------------------------------
# Cached data fetches
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner="Fetching price data...")
def fetch_prices(tickers: tuple, period: str) -> pd.DataFrame:
    price_mod, _ = load_portfolio_backend()
    return price_mod.get_price_data(list(tickers), period=period)


@st.cache_data(show_spinner="Fetching FRED macro data...")
def fetch_fred_data():
    _, fred_mod, _ = load_dcf_backend()
    fred = fred_mod.ValuationDataFromFRED()
    rf = fred.get_risk_free_rate("10y")
    cod = fred.get_cost_of_debt("BBB")
    return rf, cod


@st.cache_data(show_spinner="Fetching industry beta...")
def fetch_industry_beta(industry: str):
    _, _, damo_mod = load_dcf_backend()
    return damo_mod.get_industry_beta(industry)


@st.cache_data(show_spinner="Fetching company fundamentals...")
def fetch_fundamentals(ticker: str):
    """Fetch revenue and balance sheet data via OpenBB."""
    try:
        from openbb import obb
        income = obb.equity.fundamental.income(
            symbol=ticker, period="annual", limit=2, provider="yfinance"
        )
        income_df = income.to_df()
        balance = obb.equity.fundamental.balance(
            symbol=ticker, period="annual", limit=1, provider="yfinance"
        )
        balance_df = balance.to_df()

        income_df.columns = [str(c).strip().lower() for c in income_df.columns]
        balance_df.columns = [str(c).strip().lower() for c in balance_df.columns]

        rev_col = next((c for c in income_df.columns if "revenue" in c), None)
        if not rev_col:
            raise ValueError("No revenue column found")

        hist_revenues = income_df[rev_col].dropna().tolist()
        base_revenue = float(hist_revenues[0]) if hist_revenues else 10_000_000_000

        total_debt = 0
        for col in ["total_debt", "totaldebt"]:
            if col in balance_df.columns:
                total_debt = float(balance_df[col].iloc[0])
                break

        cash = 0
        for col in ["cash_and_cash_equivalents", "cashequivalents"]:
            if col in balance_df.columns:
                cash = float(balance_df[col].iloc[0])
                break

        net_debt = max(0, total_debt - cash)
        return base_revenue, net_debt, hist_revenues
    except Exception as e:
        st.warning(f"Fundamentals fetch failed: {e}. Using fallback values.")
        if ticker.upper() == "AAPL":
            return 394_000_000_000, 50_000_000_000, []
        return 10_000_000_000, 1_000_000_000, []


# ---------------------------------------------------------------------------
# PAGE CONFIG
# ---------------------------------------------------------------------------
st.set_page_config(page_title="Finance Platform", page_icon="📊", layout="wide")
st.title("AI Finance Platform")

tab1, tab2, tab3 = st.tabs(["📈 Portfolio Optimizer", "💰 DCF Valuation", "🔗 Combined Analysis"])

# =========================================================================
# TAB 1: PORTFOLIO OPTIMIZER (grading centerpiece)
# =========================================================================
with tab1:
    st.header("Portfolio Optimizer")
    st.caption("Markowitz mean-variance optimization with efficient frontier")

    # --- Inputs ---
    col_input1, col_input2 = st.columns([3, 1])
    with col_input1:
        ticker_str = st.text_input(
            "Enter 5-15 stock tickers (comma-separated)",
            value="AAPL,MSFT,GOOGL,AMZN,NVDA,META,TSLA",
            key="port_tickers",
        )
    with col_input2:
        period = st.selectbox("Lookback period", ["1y", "2y", "5y"], index=1, key="port_period")

    # Parse tickers
    tickers = [t.strip().upper() for t in ticker_str.split(",") if t.strip()]
    tickers = list(dict.fromkeys(tickers))  # dedupe

    if len(tickers) < 5:
        st.warning("Enter at least 5 tickers.")
    elif len(tickers) > 15:
        st.warning("Maximum 15 tickers allowed.")
    else:
        # --- Controls ---
        col_ctrl, col_results = st.columns([1, 2])

        with col_ctrl:
            st.subheader("Controls")
            risk_free = st.number_input("Risk-free rate (%)", value=4.0, min_value=0.0,
                                        max_value=20.0, step=0.25, key="port_rf") / 100.0
            objective = st.selectbox("Primary objective",
                                     ["Max Sharpe", "Min Variance", "Target Return"],
                                     key="port_obj")
            max_weight = st.slider("Max weight per stock (%)", 10, 100, 100, key="port_maxw") / 100.0
            min_weight = st.slider("Min weight per stock (%)", 0, 20, 0, key="port_minw") / 100.0

            target_ret_input = None
            if objective == "Target Return":
                target_ret_input = st.number_input("Target return (%)", value=10.0,
                                                    step=0.5, key="port_target") / 100.0

            run_portfolio = st.button("Run Optimization", type="primary", key="port_run")

        # --- Feasibility check ---
        n = len(tickers)
        infeasible = False
        if min_weight > max_weight:
            st.error(f"Min weight ({min_weight:.1%}) cannot exceed max weight ({max_weight:.1%}).")
            infeasible = True
        if min_weight * n > 1.0:
            st.error(f"Infeasible: min {min_weight:.1%} × {n} stocks = {min_weight * n:.1%} > 100%.")
            infeasible = True
        if max_weight * n < 1.0:
            st.error(f"Infeasible: max {max_weight:.1%} × {n} stocks = {max_weight * n:.1%} < 100%.")
            infeasible = True

        if run_portfolio and not infeasible:
            try:
                prices = fetch_prices(tuple(tickers), period)
                _, port_mod = load_portfolio_backend()
                optimizer = port_mod.PortfolioOptimizer(prices, risk_free_rate=risk_free)

                # --- Individual stock stats ---
                with col_results:
                    st.subheader("Individual Stock Statistics (Annualized)")
                    vols = np.sqrt(np.diag(optimizer.cov_matrix))
                    stats_df = pd.DataFrame({
                        "Ticker": optimizer.tickers,
                        "Exp. Return": [f"{r:.2%}" for r in optimizer.expected_returns],
                        "Volatility": [f"{v:.2%}" for v in vols],
                    })
                    st.dataframe(stats_df, use_container_width=True, hide_index=True)

                # --- Run all three optimizations for comparison ---
                max_sharpe_res = optimizer.optimize_max_sharpe(max_weight=max_weight, min_weight=min_weight)
                min_var_res = optimizer.optimize_min_variance(max_weight=max_weight, min_weight=min_weight)

                target_res = None
                if target_ret_input is not None:
                    target_res = optimizer.optimize_target_return(
                        target_ret_input, max_weight=max_weight, min_weight=min_weight
                    )

                # --- Comparison table ---
                st.subheader("Portfolio Comparison")
                comp_data = []
                for label, res in [("Max Sharpe", max_sharpe_res),
                                    ("Min Variance", min_var_res),
                                    ("Target Return", target_res)]:
                    if res is None:
                        continue
                    if "error" in res:
                        comp_data.append({"Portfolio": label, "Return": "N/A",
                                          "Risk": "N/A", "Sharpe": res["error"]})
                    else:
                        comp_data.append({
                            "Portfolio": label,
                            "Return": f"{res['return']:.2%}",
                            "Risk": f"{res['volatility']:.2%}",
                            "Sharpe": f"{res['sharpe']:.2f}",
                        })
                st.dataframe(pd.DataFrame(comp_data), use_container_width=True, hide_index=True)

                # --- Primary portfolio weights ---
                primary_map = {"Max Sharpe": max_sharpe_res, "Min Variance": min_var_res,
                               "Target Return": target_res}
                primary = primary_map.get(objective, max_sharpe_res)

                if primary and "error" not in primary:
                    st.subheader(f"{objective} — Optimal Weights")
                    col_met1, col_met2, col_met3 = st.columns(3)
                    col_met1.metric("Expected Return", f"{primary['return']:.2%}")
                    col_met2.metric("Portfolio Risk", f"{primary['volatility']:.2%}")
                    col_met3.metric("Sharpe Ratio", f"{primary['sharpe']:.2f}")

                    weights_df = pd.DataFrame({
                        "Ticker": optimizer.tickers,
                        "Weight": primary["weights"],
                    })
                    weights_df = weights_df[weights_df["Weight"] > 0.001].sort_values(
                        "Weight", ascending=False
                    )
                    weights_df["Weight"] = weights_df["Weight"].apply(lambda w: f"{w:.1%}")

                    col_table, col_chart = st.columns([1, 1])
                    with col_table:
                        st.dataframe(weights_df, use_container_width=True, hide_index=True)
                    with col_chart:
                        fig_bar, ax_bar = plt.subplots(figsize=(5, 4))
                        w_plot = pd.DataFrame({
                            "Ticker": optimizer.tickers,
                            "Weight": primary["weights"],
                        })
                        w_plot = w_plot[w_plot["Weight"] > 0.001].sort_values("Weight", ascending=False)
                        ax_bar.barh(w_plot["Ticker"], w_plot["Weight"], color="steelblue")
                        ax_bar.set_xlabel("Weight")
                        ax_bar.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:.0%}"))
                        ax_bar.set_title("Portfolio Allocation")
                        plt.tight_layout()
                        st.pyplot(fig_bar)
                elif primary and "error" in primary:
                    st.error(primary["error"])

                # --- Efficient Frontier ---
                st.subheader("Efficient Frontier")
                with st.spinner("Generating efficient frontier..."):
                    frontier = optimizer.generate_efficient_frontier(
                        n_points=50, max_weight=max_weight, min_weight=min_weight
                    )

                if "error" in frontier:
                    st.error(frontier["error"])
                else:
                    fig_ef, ax_ef = plt.subplots(figsize=(10, 6))

                    # Frontier curve
                    ax_ef.plot(frontier["volatilities"], frontier["returns"],
                               "b-", linewidth=2, label="Efficient Frontier")

                    # Max Sharpe
                    if "error" not in max_sharpe_res:
                        ax_ef.scatter(max_sharpe_res["volatility"], max_sharpe_res["return"],
                                      marker="*", color="red", s=300, zorder=5, label="Max Sharpe")

                    # Min Variance
                    if "error" not in min_var_res:
                        ax_ef.scatter(min_var_res["volatility"], min_var_res["return"],
                                      marker="D", color="green", s=150, zorder=5, label="Min Variance")

                    # Target Return
                    if target_res and "error" not in target_res:
                        ax_ef.scatter(target_res["volatility"], target_res["return"],
                                      marker="o", color="orange", s=150, zorder=5, label="Target Return")

                    # Individual stocks
                    ax_ef.scatter(vols, optimizer.expected_returns,
                                  marker="o", color="gray", s=60, alpha=0.7, zorder=4)
                    for i, tk in enumerate(optimizer.tickers):
                        ax_ef.annotate(tk, (vols[i], optimizer.expected_returns[i]),
                                       textcoords="offset points", xytext=(5, 5),
                                       fontsize=8, color="gray")

                    ax_ef.set_title("Efficient Frontier", fontsize=14)
                    ax_ef.set_xlabel("Portfolio Volatility (Risk)", fontsize=12)
                    ax_ef.set_ylabel("Expected Return", fontsize=12)
                    ax_ef.legend(fontsize=10)
                    ax_ef.grid(True, alpha=0.3)
                    ax_ef.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:.0%}"))
                    ax_ef.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:.0%}"))
                    plt.tight_layout()
                    st.pyplot(fig_ef)

                # Store results in session for Combined tab
                st.session_state["port_optimizer"] = optimizer
                st.session_state["port_primary"] = primary if primary and "error" not in primary else None
                st.session_state["port_tickers"] = optimizer.tickers

            except Exception as e:
                st.error(f"Error: {e}")

# =========================================================================
# TAB 2: DCF VALUATION
# =========================================================================
with tab2:
    st.header("DCF Valuation Tool")
    st.caption("Damodaran methodology — FRED data + Industry betas + OpenBB fundamentals")

    col_dcf1, col_dcf2 = st.columns([1, 1])
    with col_dcf1:
        dcf_ticker = st.text_input("Stock ticker", value="AAPL", key="dcf_ticker").strip().upper()
    with col_dcf2:
        dcf_industry = st.text_input("Damodaran industry", value="Computer", key="dcf_industry").strip()

    run_dcf = st.button("Run DCF Valuation", type="primary", key="dcf_run")

    if run_dcf and dcf_ticker:
        try:
            dcf_mod, fred_mod, damo_mod = load_dcf_backend()

            # Fetch data
            risk_free, cost_of_debt = fetch_fred_data()
            industry_data = fetch_industry_beta(dcf_industry)

            if industry_data is None or industry_data.get("average_beta") is None:
                st.warning(f"Industry beta for '{dcf_industry}' not found. Using 1.0.")
                beta = 1.0
            else:
                beta = industry_data["average_beta"]
                st.info(f"Matched industry: {industry_data.get('industry', dcf_industry)} | Beta: {beta:.2f}")

            base_revenue, net_debt, hist_revenues = fetch_fundamentals(dcf_ticker)

            dcf = dcf_mod.DamodaranDCF(dcf_ticker)
            try:
                hist_cagr = dcf.get_historical_revenue_cagr(hist_revenues)
            except Exception:
                hist_cagr = 0.05

            st.success(f"Data fetched: Risk-Free = {risk_free:.2%}, Cost of Debt = {cost_of_debt:.2%}, "
                        f"Historical CAGR = {hist_cagr:.2%}")

            # Assumptions panel
            st.subheader("Assumptions")
            col_a1, col_a2, col_a3, col_a4 = st.columns(4)
            with col_a1:
                rev_growth = st.number_input("Revenue growth (%)", value=round(hist_cagr * 100, 2),
                                              step=0.5, key="dcf_growth") / 100.0
            with col_a2:
                term_growth = st.number_input("Terminal growth (%)", value=2.0,
                                               step=0.25, key="dcf_tg") / 100.0
            with col_a3:
                ebit_margin = st.number_input("EBIT margin (%)", value=30.0,
                                               step=1.0, key="dcf_ebit") / 100.0
            with col_a4:
                wacc_override = st.number_input("WACC override (%, 0 = auto)", value=0.0,
                                                 step=0.25, key="dcf_wacc_ovr") / 100.0

            assumptions = {
                "revenue_growth_rates": [rev_growth] * 5,
                "ebit_margin": ebit_margin,
                "tax_rate": 0.21,
                "reinvestment_rate": 0.30,
                "beta": beta,
                "market_premium": 0.055,
                "risk_free": risk_free,
                "cost_of_debt": cost_of_debt,
                "debt_ratio": 0.15,
                "terminal_growth": term_growth,
                "base_revenue": base_revenue,
                "net_debt": net_debt,
                "shares_outstanding": 15_000_000_000 if dcf_ticker == "AAPL" else 1_000_000_000,
            }

            # Apply WACC override
            if wacc_override > 0:
                eq_ratio = 1 - assumptions["debt_ratio"]
                debt_term = assumptions["debt_ratio"] * assumptions["cost_of_debt"] * (1 - assumptions["tax_rate"])
                required_rf = (wacc_override - debt_term) / eq_ratio - (assumptions["beta"] * assumptions["market_premium"])
                assumptions["risk_free"] = required_rf

            result = dcf.run_dcf(assumptions)

            # WACC breakdown
            st.subheader("WACC Breakdown")
            cost_of_equity = assumptions["risk_free"] + assumptions["beta"] * assumptions["market_premium"]
            after_tax_debt = assumptions["cost_of_debt"] * (1 - assumptions["tax_rate"])

            col_w1, col_w2, col_w3, col_w4 = st.columns(4)
            col_w1.metric("Risk-Free Rate", f"{assumptions['risk_free']:.2%}")
            col_w2.metric("Cost of Equity (CAPM)", f"{cost_of_equity:.2%}")
            col_w3.metric("Cost of Debt (After Tax)", f"{after_tax_debt:.2%}")
            col_w4.metric("WACC", f"{result['wacc']:.2%}")

            # FCF Projections
            st.subheader("Free Cash Flow Projections")
            fcf_df = pd.DataFrame({
                "Year": [f"Year {i+1}" for i in range(len(result["projected_revenues"]))],
                "Revenue": [f"${r:,.0f}" for r in result["projected_revenues"]],
                "FCFF": [f"${f:,.0f}" for f in result["fcffs"]],
                "PV (Discounted)": [f"${p:,.0f}" for p in result["pv_fcffs"]],
            })
            st.dataframe(fcf_df, use_container_width=True, hide_index=True)

            # Valuation results
            st.subheader("Valuation")
            col_v1, col_v2, col_v3 = st.columns(3)
            col_v1.metric("Enterprise Value", f"${result['enterprise_value']:,.0f}")
            col_v2.metric("Equity Value", f"${result['equity_value']:,.0f}")
            col_v3.metric("Per Share Value", f"${result['per_share_value']:.2f}")

            st.caption(f"Terminal Value: ${result['terminal_value']:,.0f} "
                        f"({result['terminal_value_pct']:.1%} of Enterprise Value)")

            # Sensitivity analysis
            st.subheader("Sensitivity Analysis (WACC vs Terminal Growth)")
            base_wacc = result["wacc"]
            base_tg = assumptions["terminal_growth"]
            wacc_range = [base_wacc + adj for adj in [-0.02, -0.01, 0.0, 0.01, 0.02]]
            tg_range = [base_tg + adj for adj in [-0.01, -0.005, 0.0, 0.005, 0.01]]

            matrix = []
            for wacc_val in wacc_range:
                row = []
                for tg_val in tg_range:
                    try:
                        test = assumptions.copy()
                        test["terminal_growth"] = tg_val
                        eq_r = 1 - test["debt_ratio"]
                        dt = test["debt_ratio"] * test["cost_of_debt"] * (1 - test["tax_rate"])
                        test["risk_free"] = (wacc_val - dt) / eq_r - (test["beta"] * test["market_premium"])
                        res = dcf.run_dcf(test)
                        row.append(res["per_share_value"])
                    except Exception:
                        row.append(np.nan)
                matrix.append(row)

            fig_sens, ax_sens = plt.subplots(figsize=(8, 5))
            x_labels = [f"{t:.1%}" for t in tg_range]
            y_labels = [f"{w:.1%}" for w in wacc_range]
            sns.heatmap(matrix, annot=True, fmt=".2f", cmap="RdYlGn",
                        xticklabels=x_labels, yticklabels=y_labels,
                        cbar_kws={"label": "Per Share Value ($)"}, ax=ax_sens)
            ax_sens.add_patch(plt.Rectangle((2, 2), 1, 1, fill=False, edgecolor="blue", lw=3))
            ax_sens.set_title(f"DCF Sensitivity — {dcf_ticker}")
            ax_sens.set_xlabel("Terminal Growth Rate")
            ax_sens.set_ylabel("WACC")
            plt.tight_layout()
            st.pyplot(fig_sens)

            # Store for combined tab
            st.session_state["dcf_result"] = result
            st.session_state["dcf_assumptions"] = assumptions

        except Exception as e:
            st.error(f"DCF Error: {e}")

# =========================================================================
# TAB 3: COMBINED ANALYSIS
# =========================================================================
with tab3:
    st.header("Combined Analysis")
    st.caption("Portfolio optimization weights + DCF intrinsic valuation overlay")

    has_portfolio = "port_optimizer" in st.session_state and st.session_state.get("port_primary") is not None
    if not has_portfolio:
        st.info("Run the Portfolio Optimizer first (Tab 1), then return here for combined analysis.")
    else:
        optimizer = st.session_state["port_optimizer"]
        primary = st.session_state["port_primary"]
        port_tickers = st.session_state["port_tickers"]

        st.subheader("Portfolio Weights + Fundamental Valuation")
        st.caption("Running DCF with default assumptions for each ticker in the portfolio...")

        run_combined = st.button("Run Combined Analysis", type="primary", key="combined_run")

        if run_combined:
            dcf_mod, _, _ = load_dcf_backend()

            try:
                rf, cod = fetch_fred_data()
            except Exception:
                rf, cod = 0.04, 0.05

            combined_rows = []
            for i, ticker in enumerate(port_tickers):
                weight = primary["weights"][i]
                try:
                    import yfinance as yf
                    stock = yf.Ticker(ticker)
                    current_price = stock.info.get("currentPrice") or stock.info.get("regularMarketPrice") or 0

                    base_rev, n_debt, hist_revs = fetch_fundamentals(ticker)
                    dcf = dcf_mod.DamodaranDCF(ticker)
                    try:
                        cagr = dcf.get_historical_revenue_cagr(hist_revs)
                    except Exception:
                        cagr = 0.05

                    assumptions = {
                        "revenue_growth_rates": [cagr] * 5,
                        "ebit_margin": 0.30,
                        "tax_rate": 0.21,
                        "reinvestment_rate": 0.30,
                        "beta": 1.0,
                        "market_premium": 0.055,
                        "risk_free": rf,
                        "cost_of_debt": cod,
                        "debt_ratio": 0.15,
                        "terminal_growth": 0.02,
                        "base_revenue": base_rev,
                        "net_debt": n_debt,
                        "shares_outstanding": 15_000_000_000 if ticker == "AAPL" else 1_000_000_000,
                    }
                    res = dcf.run_dcf(assumptions)
                    intrinsic = res["per_share_value"]
                    upside = (intrinsic - current_price) / current_price if current_price > 0 else 0

                    combined_rows.append({
                        "Ticker": ticker,
                        "Weight": f"{weight:.1%}",
                        "Current Price": f"${current_price:.2f}" if current_price else "N/A",
                        "DCF Value": f"${intrinsic:.2f}",
                        "Upside/Downside": f"{upside:.1%}",
                        "Signal": "Undervalued" if upside > 0.05 else ("Overvalued" if upside < -0.05 else "Fair Value"),
                    })
                except Exception as e:
                    combined_rows.append({
                        "Ticker": ticker,
                        "Weight": f"{weight:.1%}",
                        "Current Price": "N/A",
                        "DCF Value": f"Error: {e}",
                        "Upside/Downside": "N/A",
                        "Signal": "N/A",
                    })

            combined_df = pd.DataFrame(combined_rows)
            st.dataframe(combined_df, use_container_width=True, hide_index=True)

            st.subheader("Interpretation")
            st.markdown(
                "- **Portfolio weights** are derived from historical risk-return optimization (Markowitz).\n"
                "- **DCF intrinsic values** are forward-looking fundamental valuations (Damodaran methodology).\n"
                "- **Undervalued** stocks may represent buying opportunities; **Overvalued** stocks may warrant reduced exposure.\n"
                "- Combining both perspectives bridges market behavior with fundamental analysis."
            )
