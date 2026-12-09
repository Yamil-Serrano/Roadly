import os

import pandas as pd
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000/api/v1")

st.set_page_config(page_title="Daily Ping Count", layout="wide")
st.title("Daily Ping Count")
st.markdown("View the number of pings recorded each day in the project dataset.")


@st.cache_data(ttl=60, show_spinner=False)
def fetch_daily_ping_counts():
    response = requests.get(f"{API_URL}/location-pings/daily-counts", timeout=90)
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        raise ValueError("The API response must contain an items list.")

    daily_counts = []
    for item in data["items"]:
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("date"), str)
            or not isinstance(item.get("count"), int)
        ):
            raise ValueError("The API returned a daily count with an invalid format.")
        daily_counts.append((item["date"], item["count"]))
    return daily_counts


with st.spinner("Fetching daily ping counts..."):
    try:
        counts_by_day = fetch_daily_ping_counts()
    except requests.RequestException as error:
        st.error(f"Failed to fetch pings: {error}")
        st.stop()
    except ValueError as error:
        st.error(f"Could not process the API response: {error}")
        st.stop()

st.subheader("Pings per Day")
if not counts_by_day:
    st.warning("No pings were found in the project dataset.")
    st.stop()

daily_pings = pd.DataFrame(
    counts_by_day,
    columns=["Date", "Number of pings"],
)
daily_pings["Date"] = pd.to_datetime(daily_pings["Date"])

chart_width = max(1000, len(daily_pings) * 40)
st.markdown(
    """
    <style>
    .st-key-daily-pings-chart {
        overflow-x: auto;
        overflow-y: hidden;
    }
    </style>
    """,
    unsafe_allow_html=True,
)
with st.container(key="daily-pings-chart"):
    st.bar_chart(
        daily_pings,
        x="Date",
        y="Number of pings",
        x_label="Date",
        y_label="Number of pings",
        width=chart_width,
        height=500,
    )

st.subheader("Daily Ping Counts")
st.dataframe(
    daily_pings.assign(Date=daily_pings["Date"].dt.strftime("%Y-%m-%d")),
    use_container_width=True,
    hide_index=True,
)