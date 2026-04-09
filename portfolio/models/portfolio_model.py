import numpy as np
import pandas as pd
from scipy.optimize import minimize


class PortfolioOptimizer:
    """
    Mean-variance portfolio optimizer using Markowitz framework.
    Computes optimal weights via scipy SLSQP, generates efficient frontier.
    """

    def __init__(self, prices: pd.DataFrame, risk_free_rate: float = 0.04):
        self.tickers = list(prices.columns)
        self.num_assets = len(self.tickers)
        self.risk_free_rate = risk_free_rate

        # Daily log returns
        daily_returns = np.log(prices / prices.shift(1)).dropna()

        # Annualized expected returns (mean daily * 252 trading days)
        self.expected_returns = daily_returns.mean().values * 252

        # Annualized covariance matrix (daily cov * 252)
        self.cov_matrix = daily_returns.cov().values * 252

    def portfolio_performance(self, weights: np.ndarray) -> tuple[float, float, float]:
        """Calculate portfolio return, volatility, and Sharpe ratio for given weights."""
        port_return = weights @ self.expected_returns
        port_vol = np.sqrt(weights @ self.cov_matrix @ weights)
        sharpe = (port_return - self.risk_free_rate) / port_vol if port_vol > 0 else 0.0
        return port_return, port_vol, sharpe

    def _check_feasibility(self, max_weight: float, min_weight: float) -> str | None:
        """Return an error message if constraints are infeasible, else None."""
        n = self.num_assets
        if min_weight * n > 1.0:
            return (
                f"Infeasible: min weight {min_weight:.1%} x {n} assets = {min_weight * n:.1%} > 100%. "
                f"Lower min weight to at most {1.0 / n:.1%}."
            )
        if max_weight * n < 1.0:
            return (
                f"Infeasible: max weight {max_weight:.1%} x {n} assets = {max_weight * n:.1%} < 100%. "
                f"Raise max weight to at least {1.0 / n:.1%}."
            )
        if min_weight > max_weight:
            return f"Infeasible: min weight ({min_weight:.1%}) > max weight ({max_weight:.1%})."
        return None

    def optimize_max_sharpe(self, max_weight: float = 1.0, min_weight: float = 0.0) -> dict:
        """Find the portfolio that maximizes the Sharpe ratio."""
        error = self._check_feasibility(max_weight, min_weight)
        if error:
            return {"error": error}

        n = self.num_assets
        init_weights = np.array([1.0 / n] * n)
        bounds = tuple((min_weight, max_weight) for _ in range(n))
        constraints = {"type": "eq", "fun": lambda w: np.sum(w) - 1.0}

        def neg_sharpe(w):
            ret = w @ self.expected_returns
            vol = np.sqrt(w @ self.cov_matrix @ w)
            return -(ret - self.risk_free_rate) / vol if vol > 1e-10 else 0.0

        result = minimize(neg_sharpe, init_weights, method="SLSQP",
                          bounds=bounds, constraints=constraints,
                          options={"maxiter": 1000, "ftol": 1e-12})

        weights = result.x
        ret, vol, sharpe = self.portfolio_performance(weights)
        return {
            "weights": weights,
            "return": ret,
            "volatility": vol,
            "sharpe": sharpe,
            "success": result.success,
        }

    def optimize_min_variance(self, max_weight: float = 1.0, min_weight: float = 0.0) -> dict:
        """Find the minimum variance portfolio."""
        error = self._check_feasibility(max_weight, min_weight)
        if error:
            return {"error": error}

        n = self.num_assets
        init_weights = np.array([1.0 / n] * n)
        bounds = tuple((min_weight, max_weight) for _ in range(n))
        constraints = {"type": "eq", "fun": lambda w: np.sum(w) - 1.0}

        def portfolio_vol(w):
            return np.sqrt(w @ self.cov_matrix @ w)

        result = minimize(portfolio_vol, init_weights, method="SLSQP",
                          bounds=bounds, constraints=constraints,
                          options={"maxiter": 1000, "ftol": 1e-12})

        weights = result.x
        ret, vol, sharpe = self.portfolio_performance(weights)
        return {
            "weights": weights,
            "return": ret,
            "volatility": vol,
            "sharpe": sharpe,
            "success": result.success,
        }

    def _solve_target_return(self, target_return: float,
                             max_weight: float, min_weight: float) -> dict:
        """Solve min-volatility for a target return without range validation (internal use)."""
        n = self.num_assets
        init_weights = np.array([1.0 / n] * n)
        bounds = tuple((min_weight, max_weight) for _ in range(n))
        constraints = [
            {"type": "eq", "fun": lambda w: np.sum(w) - 1.0},
            {"type": "eq", "fun": lambda w: w @ self.expected_returns - target_return},
        ]

        def portfolio_vol(w):
            return np.sqrt(w @ self.cov_matrix @ w)

        result = minimize(portfolio_vol, init_weights, method="SLSQP",
                          bounds=bounds, constraints=constraints,
                          options={"maxiter": 1000, "ftol": 1e-12})

        weights = result.x
        ret, vol, sharpe = self.portfolio_performance(weights)
        return {
            "weights": weights,
            "return": ret,
            "volatility": vol,
            "sharpe": sharpe,
            "success": result.success,
        }

    def optimize_target_return(self, target_return: float,
                               max_weight: float = 1.0, min_weight: float = 0.0) -> dict:
        """Find the minimum-volatility portfolio that achieves a target return."""
        error = self._check_feasibility(max_weight, min_weight)
        if error:
            return {"error": error}

        # Check if target is achievable
        min_var = self.optimize_min_variance(max_weight, min_weight)
        if "error" in min_var:
            return min_var

        max_achievable = max(self.expected_returns)
        min_achievable = min_var["return"]

        if target_return < min_achievable - 1e-6:
            return {
                "error": (
                    f"Target return {target_return:.2%} is below the minimum achievable "
                    f"return of {min_achievable:.2%} under current constraints."
                )
            }
        if target_return > max_achievable + 1e-6:
            return {
                "error": (
                    f"Target return {target_return:.2%} exceeds the maximum achievable "
                    f"return of {max_achievable:.2%} (best single stock)."
                )
            }

        return self._solve_target_return(target_return, max_weight, min_weight)

    def generate_efficient_frontier(self, n_points: int = 50,
                                     max_weight: float = 1.0,
                                     min_weight: float = 0.0) -> dict:
        """
        Generate the efficient frontier by sweeping target returns.
        Returns dict with lists: returns, volatilities, sharpe_ratios.
        """
        error = self._check_feasibility(max_weight, min_weight)
        if error:
            return {"error": error}

        # Find bounds of achievable returns
        min_var = self.optimize_min_variance(max_weight, min_weight)
        if "error" in min_var:
            return min_var

        min_ret = min_var["return"]
        max_ret = max(self.expected_returns)

        target_returns = np.linspace(min_ret, max_ret, n_points)
        frontier_returns = []
        frontier_vols = []
        frontier_sharpes = []

        for target in target_returns:
            result = self._solve_target_return(target, max_weight, min_weight)
            if result.get("success", False):
                frontier_returns.append(result["return"])
                frontier_vols.append(result["volatility"])
                frontier_sharpes.append(result["sharpe"])

        return {
            "returns": frontier_returns,
            "volatilities": frontier_vols,
            "sharpe_ratios": frontier_sharpes,
        }


if __name__ == "__main__":
    from portfolio.data.price_data import get_price_data

    tickers = ["AAPL", "MSFT", "GOOGL", "AMZN", "NVDA"]
    prices = get_price_data(tickers)
    opt = PortfolioOptimizer(prices)

    print("\n--- Expected Returns ---")
    for t, r in zip(opt.tickers, opt.expected_returns):
        print(f"  {t}: {r:.2%}")

    print("\n--- Max Sharpe ---")
    ms = opt.optimize_max_sharpe()
    print(f"  Return: {ms['return']:.2%}  Vol: {ms['volatility']:.2%}  Sharpe: {ms['sharpe']:.2f}")
    for t, w in zip(opt.tickers, ms["weights"]):
        print(f"    {t}: {w:.2%}")

    print("\n--- Min Variance ---")
    mv = opt.optimize_min_variance()
    print(f"  Return: {mv['return']:.2%}  Vol: {mv['volatility']:.2%}  Sharpe: {mv['sharpe']:.2f}")
