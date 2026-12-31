
import streamlit as st
import pandas as pd
from datetime import datetime
from tvDatafeed import TvDatafeed, Interval
from io import BytesIO
import websocket

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="TradingView Data Downloader",
    page_icon="📊",
    layout="wide"
)

st.title("📊 TradingView Data Downloader")
st.caption("Download 1500 Daily Bars with Volume")

# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

if "tv" not in st.session_state:
    st.session_state.tv = None

# --------------------------------------------------
# LOGIN SECTION
# --------------------------------------------------

st.subheader("TradingView Login")

username = st.text_input(
    "Enter TradingView Username/Email",
    key="tv_username"
)

password = st.text_input(
    "Enter TradingView Password",
    type="password",
    key="tv_password"
)

if st.button("Login", key="tradingview_login"):

    st.info("Login button clicked. Starting connection...")

    if not username or not password:

        st.warning("Please enter username and password.")

    else:

        try:

            st.write("Step 1: Checking WebSocket library...")

            st.write(
                "WebSocket version:",
                websocket.__version__
            )

            st.write("Step 2: Initializing TradingView...")

            # Original login method retained
            tv = TvDatafeed(username, password)

            st.session_state.tv = tv

            st.success(
                "TvDatafeed object initialized successfully."
            )

            st.info(
                "Actual TradingView authentication will be "
                "tested when historical data is requested."
            )

        except Exception as e:

            st.session_state.tv = None

            st.error("Login initialization failed.")

            st.exception(e)

# --------------------------------------------------
# LOGIN STATUS
# --------------------------------------------------

if st.session_state.tv is not None:
    st.success("TradingView connection object is available.")
else:
    st.warning("TradingView connection is not initialized.")

# --------------------------------------------------
# SYMBOL INPUT
# --------------------------------------------------

st.subheader("Stock Selection")

symbols_input = st.text_area(
    "Enter stock symbols (comma separated):",
    "RELIANCE, TCS, INFY"
)

symbols = [
    s.strip().upper()
    for s in symbols_input.split(",")
    if s.strip()
]

exchange = st.selectbox(
    "Select Exchange",
    ["NSE", "BSE"],
    index=0
)

# --------------------------------------------------
# FETCH DATA
# --------------------------------------------------

if st.button("Download Data (1500 Days)"):

    if st.session_state.tv is None:

        st.error("Please initialize TradingView login first.")

    elif not symbols:

        st.warning("Please enter at least one stock symbol.")

    else:

        tv = st.session_state.tv

        all_data = []
        failed_symbols = []

        progress = st.progress(0)
        status = st.empty()

        for i, symbol in enumerate(symbols, start=1):

            status.write(
                f"Fetching data for {symbol}..."
            )

            try:

                # Original historical data logic
                df = tv.get_hist(
                    symbol=symbol,
                    exchange=exchange,
                    interval=Interval.in_daily,
                    n_bars=1500
                )

                if df is None or df.empty:

                    st.warning(
                        f"No data available for {symbol}"
                    )

                    failed_symbols.append(symbol)

                else:

                    df = df[
                        [
                            "open",
                            "high",
                            "low",
                            "close",
                            "volume"
                        ]
                    ].copy()

                    df.reset_index(inplace=True)

                    df.rename(
                        columns={
                            df.columns[0]: "Date",
                            "open": "Open",
                            "high": "High",
                            "low": "Low",
                            "close": "Close",
                            "volume": "Volume"
                        },
                        inplace=True
                    )

                    df.insert(0, "Symbol", symbol)

                    all_data.append(df)

                    st.success(
                        f"{symbol}: {len(df)} records downloaded."
                    )

            except Exception as e:

                st.error(
                    f"Error fetching {symbol}: {e}"
                )

                failed_symbols.append(symbol)

            progress.progress(i / len(symbols))

        status.empty()

        # --------------------------------------------------
        # COMBINE DATA
        # --------------------------------------------------

        if all_data:

            final_df = pd.concat(
                all_data,
                ignore_index=True
            )

            st.subheader("Downloaded Stock Data")

            st.write(
                f"Total records: {len(final_df)}"
            )

            st.dataframe(
                final_df.head(100),
                use_container_width=True
            )

            # --------------------------------------------------
            # EXCEL DOWNLOAD
            # --------------------------------------------------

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

            buffer_xlsx.seek(0)

            filename_xlsx = (
                f"StockData_{datetime.today().strftime('%Y-%m-%d')}.xlsx"
            )

            st.download_button(
                label="📊 Download Excel",
                data=buffer_xlsx.getvalue(),
                file_name=filename_xlsx,
                mime=(
                    "application/vnd.openxmlformats-officedocument."
                    "spreadsheetml.sheet"
                )
            )

            # --------------------------------------------------
            # CSV DOWNLOAD
            # --------------------------------------------------

            csv_data = final_df.to_csv(
                index=False
            ).encode("utf-8")

            filename_csv = (
                f"StockData_{datetime.today().strftime('%Y-%m-%d')}.csv"
            )

            st.download_button(
                label="📄 Download CSV",
                data=csv_data,
                file_name=filename_csv,
                mime="text/csv"
            )

        else:

            st.warning(
                "No data available for download."
            )

        if failed_symbols:

            st.warning(
                "Failed symbols: " + ", ".join(failed_symbols)
            )

