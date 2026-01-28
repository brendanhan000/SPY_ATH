#!/usr/bin/env python3
"""
Stock All-Time High (ATH) Finder

Identifies the most recent all-time high prices for any stock ticker.
An ATH occurs when the closing price exceeds ALL previous closing prices.

Usage:
    python ath_finder.py TICKER
    python ath_finder.py TICKER -n 50
    python ath_finder.py           # Interactive mode
"""

import argparse
import sys
from typing import List, Optional

import pandas as pd
import yfinance as yf
from tabulate import tabulate


def fetch_stock_data(ticker: str) -> Optional[pd.DataFrame]:
    """
    Fetch maximum available historical data for a ticker.

    Args:
        ticker: Stock symbol (e.g., 'SPY', 'AAPL')

    Returns:
        DataFrame with historical prices or None if invalid ticker
    """
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period="max")

        if df.empty:
            return None

        df = df.reset_index()
        return df

    except Exception as e:
        print(f"Error fetching data: {e}", file=sys.stderr)
        return None


def find_all_time_highs(df: pd.DataFrame, n: int = 30) -> List[dict]:
    """
    Identify all-time high events in price history.

    Args:
        df: DataFrame with 'Close' column
        n: Number of most recent ATHs to return

    Returns:
        List of dicts with 'date', 'price', 'gain_pct', 'days_since_prev'
    """
    prices = df[["Date", "Close"]].copy()
    prices = prices.sort_values("Date").reset_index(drop=True)

    ath_list = []
    running_max = 0.0
    prev_ath_date = None
    prev_ath_price = None

    for _, row in prices.iterrows():
        date = row["Date"]
        close = row["Close"]

        if close > running_max:
            gain_pct = (
                ((close - prev_ath_price) / prev_ath_price * 100)
                if prev_ath_price
                else 0.0
            )
            days_since = (date - prev_ath_date).days if prev_ath_date else 0

            ath_list.append(
                {
                    "date": date,
                    "price": close,
                    "gain_pct": gain_pct,
                    "days_since_prev": days_since,
                }
            )

            running_max = close
            prev_ath_date = date
            prev_ath_price = close

    return ath_list[-n:] if len(ath_list) >= n else ath_list


def format_output(ath_list: List[dict], ticker: str) -> str:
    """Format ATH data as a readable table."""
    if not ath_list:
        return f"No ATH data found for {ticker}"

    headers = ["#", "Date", "Price", "Gain %", "Days Since Prev ATH"]
    rows = []

    for i, ath in enumerate(ath_list, 1):
        rows.append(
            [
                i,
                ath["date"].strftime("%Y-%m-%d"),
                f"${ath['price']:.2f}",
                f"+{ath['gain_pct']:.2f}%" if ath["gain_pct"] > 0 else "N/A",
                ath["days_since_prev"] if ath["days_since_prev"] > 0 else "N/A",
            ]
        )

    title = f"\n=== Last {len(ath_list)} All-Time Highs for {ticker.upper()} ===\n"
    table = tabulate(rows, headers=headers, tablefmt="simple")

    return title + table


def validate_ticker(ticker: str) -> bool:
    """Check if ticker is valid by attempting to fetch info."""
    try:
        stock = yf.Ticker(ticker)
        info = stock.info
        return info.get("regularMarketPrice") is not None or info.get(
            "previousClose"
        ) is not None
    except Exception:
        return False


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Find the last N all-time highs for a stock ticker.",
        epilog="Example: python ath_finder.py SPY",
    )
    parser.add_argument(
        "ticker", nargs="?", help="Stock ticker symbol (e.g., SPY, AAPL, MSFT)"
    )
    parser.add_argument(
        "-n",
        "--number",
        type=int,
        default=30,
        help="Number of ATHs to display (default: 30)",
    )

    args = parser.parse_args()

    ticker = args.ticker
    if not ticker:
        ticker = input("Enter stock ticker symbol: ").strip().upper()
    else:
        ticker = ticker.upper()

    if not ticker:
        print("Error: No ticker provided", file=sys.stderr)
        sys.exit(1)

    print(f"Fetching data for {ticker}...")

    if not validate_ticker(ticker):
        print(f"Error: '{ticker}' is not a valid ticker symbol", file=sys.stderr)
        sys.exit(1)

    df = fetch_stock_data(ticker)
    if df is None or df.empty:
        print(f"Error: Could not fetch data for {ticker}", file=sys.stderr)
        sys.exit(1)

    ath_list = find_all_time_highs(df, n=args.number)

    if not ath_list:
        print(f"No all-time highs found for {ticker}")
        sys.exit(0)

    print(format_output(ath_list, ticker))

    total_aths = len(ath_list)
    if total_aths > 1:
        avg_days = sum(a["days_since_prev"] for a in ath_list[1:]) / (total_aths - 1)
        print(f"\nSummary: {total_aths} ATHs shown")
        print(f"Average days between ATHs: {avg_days:.1f}")


if __name__ == "__main__":
    main()
