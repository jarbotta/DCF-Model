import pandas as pd
import yfinance as yf


def get_price_data(tickers: list[str], period: str = "2y") -> pd.DataFrame:
    """
    Fetch historical closing prices for a list of tickers via yfinance.
    Returns a DataFrame with dates as index and tickers as columns.
    Raises ValueError if fewer than 2 valid tickers remain after cleanup.
    """
    raw = yf.download(tickers, period=period, auto_adjust=True, progress=False)

    # yfinance column structure varies by version and auto_adjust setting.
    # With auto_adjust=True, 'Close' IS the adjusted close.
    # Handle both single-ticker (Series/flat columns) and multi-ticker (MultiIndex) cases.
    if isinstance(raw.columns, pd.MultiIndex):
        # Multi-ticker download: columns are (Price, Ticker)
        if "Close" in raw.columns.get_level_values(0):
            prices = raw["Close"]
        elif "Adj Close" in raw.columns.get_level_values(0):
            prices = raw["Adj Close"]
        else:
            raise ValueError(f"Unexpected yfinance columns: {raw.columns.tolist()}")
    else:
        # Single-ticker download: flat columns
        if "Close" in raw.columns:
            prices = raw[["Close"]]
            prices.columns = [tickers[0]]
        elif "Adj Close" in raw.columns:
            prices = raw[["Adj Close"]]
            prices.columns = [tickers[0]]
        else:
            raise ValueError(f"Unexpected yfinance columns: {raw.columns.tolist()}")

    # Drop tickers that returned no data
    valid_before = len(prices.columns)
    prices = prices.dropna(axis=1, how="all")
    dropped = valid_before - len(prices.columns)
    if dropped > 0:
        print(f"Warning: {dropped} ticker(s) returned no data and were dropped.")

    if len(prices.columns) < 2:
        raise ValueError(
            f"Need at least 2 valid tickers for portfolio optimization. "
            f"Only {len(prices.columns)} valid ticker(s) remain."
        )

    # Drop rows with any NaN (aligns all tickers to common trading dates)
    prices = prices.dropna()

    print(f"Fetched {len(prices)} trading days of price data for {len(prices.columns)} tickers.")
    return prices


if __name__ == "__main__":
    test_tickers = ["AAPL", "MSFT", "GOOGL", "AMZN", "NVDA"]
    df = get_price_data(test_tickers)
    print(df.head())
    print(f"\nShape: {df.shape}")
