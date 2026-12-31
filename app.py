
import streamlit as st
import pandas as pd
from datetime import datetime
from tvDatafeed import TvDatafeed, Interval
from io import BytesIO

# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="TradingView Data Downloader",
    page_icon="📊",
    layout="wide"
)

st.title("📊 TradingView Data Downloader")
st.caption("Download 1500 Daily Trading Bars with Volume")

# =========================================================
# SESSION STATE
# =========================================================

if "tv" not in st.session_state:
    st.session_state.tv = None

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

# =========================================================
# LOGIN SECTION
# =========================================================

st.sidebar.header("TradingView Login")

username = st.sidebar.text_input(
    "TradingView Email"
)

password = st.sidebar.text_input(
    "TradingView Password",
    type="password"
)

if st.sidebar.button("Login"):

    if not username or not password:

        st.warning("Please enter username and password.")

    else:

        try:

            # Initialize TradingView
            tv = TvDatafeed(username, password)

            # Test actual TradingView connection
            test_data = tv.get_hist(
                symbol="RELIANCE",
                exchange="NSE",
                interval=Interval.in_daily,
                n_bars=2
            )

            if test_data is not None and len(test_data) > 0:

                st.session_state.tv = tv
                st.session_state.logged_in = True

                st.success(
                    "✅ TradingView Login Successful"
                )

            else:

                st.session_state.tv = None
                st.session_state.logged_in = False

                st.error(
                    "❌ TradingView connection test failed. "
                    "No RELIANCE data received."
                )

        except Exception as e:

            st.session_state.tv = None
            st.session_state.logged_in = False

            st.error(
                f"❌ TradingView Login Error: {e}"
            )

# =========================================================
# LOGIN STATUS
# =========================================================

if st.session_state.logged_in:

    st.success("✅ TradingView connection is active.")

# =========================================================
# SYMBOL INPUT
# =========================================================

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

# =========================================================
# FETCH AND DOWNLOAD DATA
# =========================================================

if st.button("Download Data (1500 Days)"):

    if not st.session_state.logged_in:

        st.error("⚠️ Please login first.")

    elif not symbols:

        st.warning("Please enter at least one stock symbol.")

    else:

        tv = st.session_state.tv

        all_data = []
        failed_symbols = []

        progress = st.progress(0)

        status = st.empty()

        total_symbols = len(symbols)

        # =================================================
        # FETCH DATA FOR EACH SYMBOL
        # =================================================

        for i, symbol in enumerate(symbols, start=1):

            status.write(
                f"Fetching {symbol} ({i}/{total_symbols})..."
            )

            try:

                # Fetch 1500 daily bars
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

                    # Select required columns
                    df = df[
                        [
                            "open",
                            "high",
                            "low",
                            "close",
                            "volume"
                        ]
                    ].copy()

                    # Convert index into Date column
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

                    # Insert symbol column
                    df.insert(
                        0,
                        "Symbol",
                        symbol
                    )

                    all_data.append(df)

                    st.success(
                        f"✅ {symbol}: {len(df)} bars downloaded."
                    )

            except Exception as e:

                failed_symbols.append(symbol)

                st.error(
                    f"Error fetching {symbol}: {e}"
                )

            progress.progress(
                i / total_symbols
            )

        status.empty()

        # =================================================
        # COMBINE ALL DATA
        # =================================================

        if all_data:

            final_df = pd.concat(
                all_data,
                ignore_index=True
            )

            st.subheader("📋 Downloaded Stock Data")

            st.write(
                f"Total records downloaded: {len(final_df):,}"
            )

            st.dataframe(
                final_df.head(100),
                use_container_width=True
            )

            # =================================================
            # EXCEL DOWNLOAD
            # =================================================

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
                label="📊 Download Excel (1500 Days)",
                data=buffer_xlsx.getvalue(),
                file_name=filename_xlsx,
                mime=(
                    "application/vnd.openxmlformats-officedocument."
                    "spreadsheetml.sheet"
                )
            )

            # =================================================
            # CSV DOWNLOAD
            # =================================================

            csv_data = final_df.to_csv(
                index=False
            ).encode("utf-8")

            filename_csv = (
                f"StockData_{datetime.today().strftime('%Y-%m-%d')}.csv"
            )

            st.download_button(
                label="📄 Download CSV (1500 Days)",
                data=csv_data,
                file_name=filename_csv,
                mime="text/csv"
            )

        else:

            st.warning(
                "No data available for download."
            )

        # =================================================
        # FAILED SYMBOL REPORT
        # =================================================

        if failed_symbols:

            st.warning(
                "Failed symbols: "
                + ", ".join(failed_symbols)
            )

