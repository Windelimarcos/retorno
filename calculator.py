import yfinance as yf
import pandas as pd
import numpy as np

def fetch_data(ticker):
    """
    Fetches historical data and dividends for a given ticker.
    Adds '.SA' if not present for Brazilian stocks.
    Handles Brazilian indices like IBOV (^BVSP).
    """
    # Map common Brazilian indices to their Yahoo Finance tickers
    index_map = {
        'IBOV': '^BVSP',
        'IBOVESPA': '^BVSP',
        'IFIX': 'IFIX.SA',
        'IBXX': '^BVSP',  # Secondary market
    }

    # Check if it's a known index
    ticker_upper = ticker.upper()
    if ticker_upper in index_map:
        ticker = index_map[ticker_upper]
    # Don't add .SA to indices (starting with ^) or already formatted tickers
    elif not ticker.startswith('^') and not ticker.endswith('.SA'):
        ticker += '.SA'

    stock = yf.Ticker(ticker)

    # Use auto_adjust=True (default) to get split-adjusted prices
    # This is the correct approach for calculating returns
    history = stock.history(period="max", auto_adjust=True)

    # Get dividends separately - these are already adjusted for splits
    dividends = stock.dividends

    return history, dividends, stock

def calculate_return(ticker, initial_amount, start_date):
    """
    Calculates the total return of an investment with dividend reinvestment.
    
    Uses Adjusted Close prices which already account for stock splits.
    Dividends are tracked separately and reinvested at the Adjusted Close price.
    
    Args:
        ticker (str): The stock symbol.
        initial_amount (float): Initial investment in BRL.
        start_date (str or pd.Timestamp): The date to start the simulation.
        
    Returns:
        dict: Summary results (final value, shares, etc.)
        pd.DataFrame: Daily value history.
    """
    history, dividends, stock = fetch_data(ticker)

    # Check if data was found
    if history.empty:
        return None, None

    # Ensure index is timezone-naive (handle both timezone-aware and naive indices)
    if hasattr(history.index, 'tz') and history.index.tz is not None:
        history.index = history.index.tz_localize(None)
    if hasattr(dividends.index, 'tz') and dividends.index.tz is not None:
        dividends.index = dividends.index.tz_localize(None)
    
    # Filter for start date
    start_date = pd.to_datetime(start_date)
    history = history[history.index >= start_date]
    dividends = dividends[dividends.index >= start_date]
    
    if history.empty:
        return None, None
    
    # Initial purchase using Adjusted Close
    first_day = history.iloc[0]
    initial_price = first_day['Close']  # This is already adjusted
    initial_shares = initial_amount / initial_price
    
    # ========================================
    # Simulation WITH dividend reinvestment
    # ========================================
    current_shares = initial_shares
    cumulative_dividends = 0.0
    
    # Create a shares tracking dict
    shares_map = {history.index[0]: initial_shares}
    
    # Filter dividends that have corresponding price data
    valid_dividends = dividends[dividends.index.isin(history.index)]
    
    for date, dividend_per_share in valid_dividends.items():
        if dividend_per_share > 0:
            # Get the adjusted close price on dividend date
            try:
                price = history.loc[date, 'Close']
            except KeyError:
                continue
            
            # Calculate dividend payout
            dividend_payout = current_shares * dividend_per_share
            cumulative_dividends += dividend_payout
            
            # Reinvest: buy more shares at current price
            new_shares = dividend_payout / price
            current_shares += new_shares
            shares_map[date] = current_shares
    
    # Build simulation dataframe
    simulation = history[['Close']].copy()
    
    shares_series = pd.Series(shares_map).reindex(history.index)
    shares_series = shares_series.ffill().bfill()
    
    simulation['Shares'] = shares_series
    simulation['Portfolio_Value'] = simulation['Shares'] * simulation['Close']
    
    # ========================================
    # Simulation WITHOUT dividend reinvestment
    # (Just price appreciation - initial shares held)
    # ========================================
    simulation['Value_No_Reinvest'] = initial_shares * simulation['Close']
    
    final_row = simulation.iloc[-1]
    
    summary = {
        'Final Balance': final_row['Portfolio_Value'],
        'Total Return %': ((final_row['Portfolio_Value'] - initial_amount) / initial_amount) * 100,
        'Initial Investment': initial_amount,
        'Final Shares': final_row['Shares'],
        'Total Dividends Reinvested': cumulative_dividends,
        'Value Without Reinvestment': final_row['Value_No_Reinvest']
    }
    
    return summary, simulation

if __name__ == "__main__":
    # Test with ITUB4 from November 2000
    print("Testing ITUB4 from 2000-11-01 with R$ 1200...")
    s, df = calculate_return('ITUB4', 1200, '2000-11-01')
    if s:
        print(f"Final Balance (With Reinvestment): R$ {s['Final Balance']:,.2f}")
        print(f"Final Balance (Without Reinvestment): R$ {s['Value Without Reinvestment']:,.2f}")
        print(f"Total Return: {s['Total Return %']:.2f}%")
        print(f"Total Dividends Reinvested: R$ {s['Total Dividends Reinvested']:,.2f}")
        print(f"Final Shares: {s['Final Shares']:.4f}")
