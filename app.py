import streamlit as st
import pandas as pd 
import requests
import os
from datetime import datetime

#BACK END --------------------------------------------
def is_valid_ticker(ticker):
    """"Uses Yahaoo finance to verify a ticker"""
    headers = {'User-Agent': 'Mozilla/5.0'}
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?interval=1d"

    try:
        response = requests.get(url, headers=headers)
        if response.status_code != 200:
            return False
        data = response.json()
        return data.get('chart', {}).get('result') is not None
    except:
        return False
    
def fetch_enclosing_prices(tickers):
    """Fetches all ticker data"""
    prices = {}
    headers = {'User-Agent': 'Mozilla/5.0'}
    for ticker in tickers:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?interval=1d"
        try:
            response = requests.get(url, headers=headers)
            data = response.json()
            prices[ticker] = data['chart']['result'][0]['meta']['regularMarketPrice']
        except:
            prices[ticker] = "N/A"
    return prices

def log_to_csv(data_dict, active_tickers, filename="market_data.csv"):
    """Logs info to the csv"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    file_exists = os.path.isfile(filename)

    new_data = {"Timestamp": [timestamp]}
    for ticker in active_tickers:
        new_data[ticker] = [data_dict.get(ticker, "N/A")]
    new_df = pd.DataFrame(new_data)
    
    if file_exists:
        try:
            old_df = pd.read_csv(filename)
            combined_df = pd.concat([old_df, new_df], ignore_index=True)
            combined_df.to_csv(filename, index=False)
        except:
            new_df.to_csv(filename, index=False)
    else:
        new_df.to_csv(filename, index=False)

#FRONT END---------------------------------------------
st.set_page_config(page_title="Macro Market Tracker", layout="centered")
st.title("Macro Market Tracker")
st.subheader("Track and log sector closing prices in real-time")

if "tracked_tickers" not in st.session_state:
    st.session_state.tracked_tickers = ["XLE", "ITA"]

st.sidebar.header("Manage Tickers")
current_list = ", ".join(st.session_state.tracked_tickers)
st.sidebar.write(f"**Currently Tracking:** {current_list}")

new_ticker = st.sidebar.text_input("Add Ticker Symbol: ", value="").strip().upper()
if st.sidebar.button("Validate & Add"):
    if new_ticker == "":
        st.sidebar.warning("Please enter a symbol.")
    elif new_ticker in st.session_state.tracked_tickers:
        st.sidebar.info(f"'{new_ticker}' is already being tracked.")
    else:
        with st.sidebar.spinner(f"Validating {new_ticker}"):
            if is_valid_ticker(new_ticker):
                st.session_state.tracked_tickers.append(new_ticker)
                st.sidebar.success(f"Added {new_ticker}!")
                st.rerun()
            else:
                st.sidebar.error(f"'{new_ticker}' is invalid or univailable")
            
if st.sidebar.button("Reset to Default (XLE/ITA)"):
    st.session_state.tracked_tickers = ["XLE", "ITA"]
    st.sidebar.success("Reset Successful")
    st.rerun()

st.write("---")
if st.button("Fetch & Log Current Prices", type="primary"):
    with st.spinner("Querrying Yahoo Finance API..."):
        current_prices = fetch_enclosing_prices(st.session_state.tracked_tickers)
        
        st.write("Current Market Snapshot")
        cols = st.columns(len(current_prices))
        for idx, (ticker, price) in enumerate(current_prices.items()):
            with cols[idx]:
                if price != "N/A":
                    st.metric(label=ticker, value=f"${price:,.2f}")
                else:
                    st.metric(label=ticker, value="Error")
        
        log_to_csv(current_prices, st.session_state.tracked_tickers)
        st.toast("Data successfully logged to CSV file", icon="💾")
        
st.write("---")
st.write("Historical Log Viewer")
if os.path.isfile("market_data.csv"):
    try:
        df = pd.read_csv("market_data.csv")
        st.dataframe(df, use_container_width=True)
    except:
        st.info("The historical data file is empty.")
else:
    st.info("No historical logs found.")