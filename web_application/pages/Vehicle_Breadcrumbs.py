import streamlit as st
import pandas as pd
import requests
import folium
from streamlit_folium import st_folium
from datetime import datetime, timedelta
from html import escape
import os

st.set_page_config(page_title="Vehicle Breadcrumb", layout="wide")

st.title("Vehicle Breadcrumb")
st.markdown("Retrieve a vehicle's pings for a time range and display its breadcrumb trail.")

st.sidebar.header("Vehicle and Time Range")
vehicle_id = st.sidebar.text_input("Vehicle Identifier").strip()
if "breadcrumb_end_time" not in st.session_state:
    st.session_state["breadcrumb_end_time"] = datetime.now()
if "breadcrumb_start_time" not in st.session_state:
    st.session_state["breadcrumb_start_time"] = (
        st.session_state["breadcrumb_end_time"] - timedelta(hours=1)
    )

start_time = st.sidebar.datetime_input("Start Timestamp", key="breadcrumb_start_time")
end_time = st.sidebar.datetime_input("End Timestamp", key="breadcrumb_end_time")

if not vehicle_id:
    st.info("Enter a vehicle identifier to retrieve its breadcrumb.")
    st.stop()

if start_time > end_time:
    st.error("Start timestamp must be earlier than or equal to end timestamp.")
    st.stop()

API_BASE_URL = os.getenv("API_URL", "http://127.0.0.1:8000/api/v1")
params = {
    "from_ts": start_time.isoformat(),
    "to_ts": end_time.isoformat(),
    "limit": 5000,
}

with st.spinner("Fetching vehicle pings from the API..."):
    try:
        response = requests.get(f"{API_BASE_URL}/vehicles/{vehicle_id}/pings", params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
        trip_response = requests.get(f"{API_BASE_URL}/vehicles/{vehicle_id}/trips", params=params, timeout=30)
        trip_response.raise_for_status()
        trip_data = trip_response.json()
    except requests.RequestException as error:
        st.error(f"Failed to fetch vehicle pings: {error}")
        st.stop()
    except ValueError as error:
        st.error(f"The API returned invalid JSON: {error}")
        st.stop()

if not isinstance(data, dict) or not isinstance(data.get("items"), list):
    st.error("The API response must contain an items list.")
    st.stop()

if not isinstance(trip_data, dict) or not isinstance(trip_data.get("items"), list):
    st.error("The trips API response must contain an items list.")
    st.stop()

trips = trip_data["items"]
pings = []
for ping in data["items"]:
    geometry = ping.get("geom", {})
    coordinates = geometry.get("coordinates", [])
    if geometry.get("type") != "Point" or len(coordinates) < 2:
        st.error("The API returned a vehicle ping without valid Point coordinates.")
        st.stop()

    ping_time = pd.to_datetime(ping.get("ts"), utc=True, errors="coerce")
    trip_id = None
    for trip in trips:
        trip_start = pd.to_datetime(trip.get("start_ts"), utc=True, errors="coerce")
        trip_end = pd.to_datetime(trip.get("end_ts"), utc=True, errors="coerce")
        if pd.notna(ping_time) and pd.notna(trip_start) and pd.notna(trip_end) and trip_start <= ping_time <= trip_end:
            trip_id = trip.get("trip_id")
            break

    pings.append({
        "timestamp": ping.get("ts"),
        "trip_id": trip_id,
        "vehicle_id": ping.get("vehicle_id", vehicle_id),
        "longitude": coordinates[0],
        "latitude": coordinates[1],
    })

if pings:
    ping_table = pd.DataFrame(pings)
    ping_table["_sort_timestamp"] = pd.to_datetime(ping_table["timestamp"], errors="coerce")
    ping_table = ping_table.sort_values("_sort_timestamp", na_position="last").drop(columns="_sort_timestamp")
    pings = ping_table.to_dict("records")

trip_ids = list(dict.fromkeys(ping["trip_id"] for ping in pings if ping["trip_id"] is not None))
st.subheader("Breadcrumb Result")
if trip_ids:
    st.markdown("**Trip ID:** " + ", ".join(str(trip_id) for trip_id in trip_ids))
else:
    st.markdown("**Trip ID:** No trip associated with these pings")

if not pings:
    st.warning("No vehicle pings found for the selected vehicle and time range.")
    st.stop()

center_lat = sum(ping["latitude"] for ping in pings) / len(pings)
center_lon = sum(ping["longitude"] for ping in pings) / len(pings)
m = folium.Map(location=[center_lat, center_lon], zoom_start=14, tiles="OpenStreetMap")
locations = [(ping["latitude"], ping["longitude"]) for ping in pings]

for index in range(len(pings) - 1):
    trip_id = pings[index]["trip_id"]
    if trip_id is not None and trip_id == pings[index + 1]["trip_id"]:
        folium.PolyLine(
            locations=[locations[index], locations[index + 1]],
            color="blue",
            weight=4,
            opacity=0.8,
        ).add_to(m)

for ping, location in zip(pings, locations):
    popup = (
        f"<b>Timestamp:</b> {escape(str(ping['timestamp'] or 'N/A'))}<br>"
        f"<b>Trip ID:</b> {escape(str(ping['trip_id'] or 'N/A'))}"
    )
    folium.CircleMarker(
        location=location,
        radius=5,
        color="blue",
        fill=True,
        fill_opacity=0.8,
        popup=folium.Popup(popup, max_width=250),
    ).add_to(m)

st_folium(m, width=1000, height=500, returned_objects=[])
