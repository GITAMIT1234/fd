
import streamlit as st
import pandas as pd
from datetime import datetime
from tvDatafeed import TvDatafeed, Interval
from io import BytesIO

# ------------------------------------------------
# PAGE CONFIGURATION
# ------------------------------------------------

st.set_page_config(
    page_title="TradingView Data Downloader",
    page_icon="📊",
    layout="wide"
)

st.title("📊 TradingView Data Downloader")
st.caption("1500 Daily Trading Bars with Volume")

# ------------------------------------------------
# SESSION INITIALIZATION
# ------------------------------------------------

if "tv" not in st.session_state:
    st.session_state.tv = None

# ------------------------------------------------
# 1. LOGIN SECTION
# ------------------------------------------------

st.subheader("1. TradingView Login")

username = st.text_input(
    "Enter TradingView Username/Email"
)

password = st.text_input(
    "Enter TradingView Password",
    type="password"
)

if st.button("Login"):

    try:
        # ORIGINAL LOGIN METHOD PRESERVED
        st.session_state.tv = TvDatafeed(
            username,
            password
        )

        st.success("Login initialized successfully!")

    except Exception as e:

        st.session_state.tv = None

        st.error(f"Login failed: {e}")

# ------------------------------------------------
# 2. SYMBOL INPUT
# ------------------------------------------------

st.divider()

st.subheader("2. Select Stocks")

symbols_input = st.text_area(
    "Enter stock symbols (comma separated):",
    "RELIANCE, TCS, INFY"
)

symbols = list(dict.fromkeys(
    s.strip().upper()
    for s in symbols_input.split(",")
    if s.strip()
))

exchange = st.selectbox(
    "Select Exchange",
    ["NSE", "BSE"],
    index=0
)

# ------------------------------------------------
# 3. FETCH AND DOWNLOAD DATA
# ------------------------------------------------

st.divider()

st.subheader("3. Download Historical Data")

if st.button("Download Data (1500 Days)"):

    if st.session_state.tv is None:

        st.error("Please login first!")

    elif not symbols:

        st.warning("Please enter stock symbols.")

    else:

        tv = st.session_state.tv

        all_data = []
        failed_symbols = []

        progress = st.progress(0)
        status = st.empty()

        for i, symbol in enumerate(symbols, start=1):

            status.info(
                f"Fetching {symbol} ({i}/{len(symbols)})"
            )

            try:

                # ORIGINAL TRADINGVIEW DATA REQUEST PRESERVED

                df = tv.get_hist(
                    symbol=symbol,
                    exchange=exchange,
                    interval=Interval.in_daily,
                    n_bars=1500
                )

                if df is None or df.empty:

                    failed_symbols.append(
                        (symbol, "No historical data returned")
                    )

                else:

                    # Select OHLCV columns

                    df = df[
                        ["open", "high", "low", "close", "volume"]
                    ].copy()

                    # Convert index into Date column

                    df.reset_index(inplace=True)

                    df.rename(
                        columns={df.columns[0]: "Date"},
                        inplace=True
                    )

                    # Rename market data columns

                    df.rename(
                        columns={
                            "open": "Open",
                            "high": "High",
                            "low": "Low",
                            "close": "Close",
                            "volume": "Volume"
                        },
                        inplace=True
                    )

                    # Add stock symbol

                    df.insert(0, "Symbol", symbol)

                    all_data.append(df)

                    st.write(
                        f"✅ {symbol}: {len(df)} daily bars downloaded"
                    )

            except Exception as e:

                failed_symbols.append(
                    (symbol, str(e))
                )

            progress.progress(i / len(symbols))

        status.empty()

        # ------------------------------------------------
        # 4. COMBINE RESULTS
        # ------------------------------------------------

        if all_data:

            final_df = pd.concat(
                all_data,
                ignore_index=True
            )

            st.success(
                f"Successfully downloaded {len(final_df)} records."
            )

            st.subheader("Historical Data Preview")

            st.dataframe(
                final_df.head(100),
                use_container_width=True
            )

            # ------------------------------------------------
            # 5. EXCEL DOWNLOAD
            # ------------------------------------------------

            buffer_xlsx = BytesIO()

            with pd.ExcelWriter(
                buffer_xlsx,
                engine="openpyxl"
            ) as writer:

                final_df.to_excel(
                    writer,
                    index=False,
                    sheet_name="StockData"
                )

            filename_date = datetime.today().strftime("%Y-%m-%d")

            st.download_button(
                label="📊 Download Excel (1500 Days)",
                data=buffer_xlsx.getvalue(),
                file_name=f"StockData_{filename_date}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

            # ------------------------------------------------
            # 6. CSV DOWNLOAD
            # ------------------------------------------------

            csv_data = final_df.to_csv(
                index=False
            ).encode("utf-8-sig")

            st.download_button(
                label="📄 Download CSV (1500 Days)",
                data=csv_data,
                file_name=f"StockData_{filename_date}.csv",
                mime="text/csv"
            )

        else:

            st.warning(
                "No stock data available for download."
            )

        # ------------------------------------------------
        # 7. FAILED SYMBOL REPORT
        # ------------------------------------------------

        if failed_symbols:

            st.warning("Some symbols could not be downloaded.")

            for symbol, error in failed_symbols:

                with st.expander(f"Error: {symbol}"):

                    st.write(error)

st.divider()

st.caption(
    "Data source: TradingView via tvDatafeed."
)

