import sys
import numpy as np
import matplotlib.pyplot as plt
from data.price_data import get_price_data
from models.portfolio_model import PortfolioOptimizer


def get_float_input(prompt: str, default: float) -> float:
    """Safely get float input from user, falling back to default."""
    while True:
        try:
            val = input(prompt).strip()
            if not val:
                return default
            return float(val)
        except ValueError:
            print("Invalid input. Please enter a number.")


def get_tickers() -> list[str]:
    """Get and validate ticker input from user."""
    print("\n=== Portfolio Optimizer ===\n")
    print("Enter 5-15 stock tickers separated by commas.")
    print("Example: AAPL,MSFT,GOOGL,AMZN,NVDA,META,TSLA\n")

    while True:
        raw = input("Tickers: ").strip()
        if not raw:
            print("No tickers entered. Please try again.")
            continue

        tickers = [t.strip().upper() for t in raw.split(",") if t.strip()]
        tickers = list(dict.fromkeys(tickers))  # Remove duplicates, preserve order

        if len(tickers) < 5:
            print(f"Need at least 5 tickers (got {len(tickers)}). Please try again.")
            continue
        if len(tickers) > 15:
            print(f"Maximum 15 tickers allowed (got {len(tickers)}). Please try again.")
            continue

        return tickers


def print_stock_stats(optimizer: PortfolioOptimizer):
    """Display individual stock statistics before optimization."""
    print("\n--- Individual Stock Statistics (Annualized) ---")
    print(f"{'Ticker':<8} {'Exp. Return':>12} {'Volatility':>12}")
    print("-" * 34)

    vols = np.sqrt(np.diag(optimizer.cov_matrix))
    for ticker, ret, vol in zip(optimizer.tickers, optimizer.expected_returns, vols):
        print(f"{ticker:<8} {ret:>11.2%} {vol:>11.2%}")


def print_portfolio(label: str, result: dict, tickers: list[str]):
    """Display a portfolio optimization result."""
    print(f"\n=== {label} ===")

    if "error" in result:
        print(f"  {result['error']}")
        return

    print(f"  Expected Return: {result['return']:.2%}")
    print(f"  Portfolio Risk:  {result['volatility']:.2%}")
    print(f"  Sharpe Ratio:    {result['sharpe']:.2f}")
    print(f"\n  {'Ticker':<8} {'Weight':>8}")
    print(f"  {'-' * 18}")

    for ticker, w in zip(tickers, result["weights"]):
        if w > 0.001:  # Only show non-negligible weights
            print(f"  {ticker:<8} {w:>7.1%}")


def get_constraints(num_assets: int) -> tuple[float, float]:
    """Get weight constraints from user with feasibility validation."""
    while True:
        max_w = get_float_input(
            f"\nMax weight per stock in % (default 100, e.g. 20 for 20%): ", 100.0
        ) / 100.0
        min_w = get_float_input(
            f"Min weight per stock in % (default 0, e.g. 2 for 2%): ", 0.0
        ) / 100.0

        # Feasibility checks
        if min_w > max_w:
            print(f"Min weight ({min_w:.1%}) cannot exceed max weight ({max_w:.1%}). Try again.")
            continue
        if min_w * num_assets > 1.0:
            print(
                f"Infeasible: min {min_w:.1%} x {num_assets} stocks = {min_w * num_assets:.1%} > 100%. "
                f"Max allowed min weight: {1.0 / num_assets:.1%}."
            )
            continue
        if max_w * num_assets < 1.0:
            print(
                f"Infeasible: max {max_w:.1%} x {num_assets} stocks = {max_w * num_assets:.1%} < 100%. "
                f"Min allowed max weight: {1.0 / num_assets:.1%}."
            )
            continue

        return max_w, min_w


def plot_efficient_frontier(optimizer: PortfolioOptimizer,
                            frontier: dict,
                            max_sharpe: dict,
                            min_var: dict,
                            target_portfolio: dict | None = None):
    """Render the efficient frontier with matplotlib."""
    if "error" in frontier:
        print(f"\nCannot plot frontier: {frontier['error']}")
        return

    fig, ax = plt.subplots(figsize=(10, 7))

    # Efficient frontier curve
    ax.plot(frontier["volatilities"], frontier["returns"],
            "b-", linewidth=2, label="Efficient Frontier")

    # Max Sharpe portfolio
    if "error" not in max_sharpe:
        ax.scatter(max_sharpe["volatility"], max_sharpe["return"],
                   marker="*", color="red", s=300, zorder=5, label="Max Sharpe")

    # Min Variance portfolio
    if "error" not in min_var:
        ax.scatter(min_var["volatility"], min_var["return"],
                   marker="D", color="green", s=150, zorder=5, label="Min Variance")

    # Target return portfolio
    if target_portfolio and "error" not in target_portfolio:
        ax.scatter(target_portfolio["volatility"], target_portfolio["return"],
                   marker="o", color="orange", s=150, zorder=5, label="Target Return")

    # Individual stocks
    vols = np.sqrt(np.diag(optimizer.cov_matrix))
    ax.scatter(vols, optimizer.expected_returns,
               marker="o", color="gray", s=60, alpha=0.7, zorder=4)
    for i, ticker in enumerate(optimizer.tickers):
        ax.annotate(ticker, (vols[i], optimizer.expected_returns[i]),
                    textcoords="offset points", xytext=(5, 5), fontsize=8, color="gray")

    ax.set_title("Efficient Frontier", fontsize=14)
    ax.set_xlabel("Portfolio Volatility (Risk)", fontsize=12)
    ax.set_ylabel("Expected Return", fontsize=12)
    ax.legend(fontsize=10)
    ax.grid(True, alpha=0.3)

    # Format axes as percentages
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:.0%}"))
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:.0%}"))

    plt.tight_layout()
    print("\nDisplaying Efficient Frontier... (Close window to continue)")
    plt.show(block=True)


def run_optimization_loop(optimizer: PortfolioOptimizer):
    """Main optimization loop — allows re-running with different constraints."""
    while True:
        # Get constraints
        max_w, min_w = get_constraints(optimizer.num_assets)
        print(f"\nConstraints: max weight = {max_w:.1%}, min weight = {min_w:.1%}")

        # Run Max Sharpe
        print("\nOptimizing...")
        max_sharpe = optimizer.optimize_max_sharpe(max_weight=max_w, min_weight=min_w)
        print_portfolio("Max Sharpe Portfolio", max_sharpe, optimizer.tickers)

        # Run Min Variance
        min_var = optimizer.optimize_min_variance(max_weight=max_w, min_weight=min_w)
        print_portfolio("Min Variance Portfolio", min_var, optimizer.tickers)

        # Optional target return
        target_portfolio = None
        target_input = input(
            "\nEnter a target return % to optimize for (or press Enter to skip): "
        ).strip()
        if target_input:
            try:
                target_ret = float(target_input) / 100.0
                target_portfolio = optimizer.optimize_target_return(
                    target_ret, max_weight=max_w, min_weight=min_w
                )
                print_portfolio(f"Target Return ({target_ret:.2%}) Portfolio",
                                target_portfolio, optimizer.tickers)
            except ValueError:
                print("Invalid input. Skipping target return optimization.")

        # Generate and plot efficient frontier
        print("\nGenerating efficient frontier...")
        frontier = optimizer.generate_efficient_frontier(
            n_points=50, max_weight=max_w, min_weight=min_w
        )
        plot_efficient_frontier(optimizer, frontier, max_sharpe, min_var, target_portfolio)

        # Re-run option
        again = input("\nWould you like to re-run with different constraints? (y/n): ").strip().lower()
        if again != "y":
            break


def main():
    """Entry point for the Portfolio Optimizer."""
    try:
        # Step 1: Get tickers
        tickers = get_tickers()

        # Step 2: Fetch price data
        print(f"\nFetching historical price data for: {', '.join(tickers)}...")
        prices = get_price_data(tickers, period="2y")

        # Step 3: Risk-free rate
        rf = get_float_input(
            "\nRisk-free rate % (default 4.0, e.g. enter 5.25 for 5.25%): ", 4.0
        ) / 100.0
        print(f"Using risk-free rate: {rf:.2%}")

        # Step 4: Build optimizer and show stock stats
        optimizer = PortfolioOptimizer(prices, risk_free_rate=rf)
        print_stock_stats(optimizer)

        # Steps 5-9: Optimization loop
        run_optimization_loop(optimizer)

        print("\nPortfolio optimization complete.")

    except KeyboardInterrupt:
        print("\n\nExiting.")
        sys.exit(0)
    except Exception as e:
        print(f"\nError: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
