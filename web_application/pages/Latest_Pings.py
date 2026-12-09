import os
import requests
import pandas as pd
import folium
import streamlit as st
from folium.plugins import MarkerCluster # for the clustering of markers on the map that overlap
from streamlit_folium import st_folium
from folium.plugins import Draw # the rectangle thing that selects the area on the map.

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000/api/v1")

st.set_page_config(page_title="Latest Vehicle Pings", layout="wide")
st.title("Latest Vehicle Pings")


@st.cache_data(ttl=60, show_spinner=False)
def fetch_latest_pings(bbox):
    params = {"bbox": bbox} if bbox else {}
    r = requests.get(f"{API_URL}/location-pings/latest", params=params, timeout=90)
    r.raise_for_status()
    return r.json()["items"]


# --- SIDEBAR: BBOX FILTER ---
st.sidebar.header("Bounding Box Filter")
mode = st.sidebar.radio("Filter mode", ["None", "Manual coordinates", "Draw on map"])

bbox = None
if mode == "Manual coordinates":
    min_lon = st.sidebar.number_input("Min Longitude", value=-67.25, format="%.6f")
    min_lat = st.sidebar.number_input("Min Latitude", value=18.00, format="%.6f")
    max_lon = st.sidebar.number_input("Max Longitude", value=-66.95, format="%.6f")
    max_lat = st.sidebar.number_input("Max Latitude", value=18.30, format="%.6f")
    if min_lon >= max_lon or min_lat >= max_lat:
        st.sidebar.error("Min values must be smaller than max values.")
        st.stop()
    bbox = f"{min_lon},{min_lat},{max_lon},{max_lat}"
elif mode == "Draw on map":
    bbox = st.session_state.get("drawn_bbox")
    if bbox is None:
        st.sidebar.info("Use the rectangle tool on the map (top-left toolbar) to select an area.")
    if st.sidebar.button("Clear selection"):
        st.session_state.pop("drawn_bbox", None)
        st.rerun()

# --- API REQUEST ---
with st.spinner("Fetching latest pings from the API..."):
    try:
        items = fetch_latest_pings(bbox)
    except Exception as e:
        st.error(f"Failed to fetch data: {e}")
        st.stop()

rows = []
for it in items:
    lon, lat = it["geom"]["coordinates"][:2]
    rows.append({
        "vehicle_id": it["vehicle_id"],
        "plate_number": it["plate_number"],
        "ping_id": it["ping_id"],
        "ts": it["ts"],
        "speed_kph": it["speed_kph"],
        "lat": lat,
        "lon": lon,
    })
df = pd.DataFrame(rows)

# --- MAP ---
st.subheader("Interactive Map")
if df.empty:
    st.warning("No vehicles found for this selection.")
    center = [18.2, -67.14]
else:
    center = [df["lat"].mean(), df["lon"].mean()]

m = folium.Map(location=center, zoom_start=11)

if mode == "Draw on map":
    Draw(
        export=False,
        draw_options={"rectangle": True, "polyline": False, "polygon": False,
                      "circle": False, "marker": False, "circlemarker": False},
        edit_options={"edit": False},
    ).add_to(m)

cluster = MarkerCluster().add_to(m)
for r in df.itertuples():
    popup_content = (
        f"<b>Vehicle:</b> {r.vehicle_id} ({r.plate_number})<br>"
        f"<b>Ping ID:</b> {r.ping_id}<br>"
        f"<b>ts:</b> {r.ts}<br>"
        f"<b>Speed:</b> {r.speed_kph} kph"
    )
    folium.Marker(
        location=[r.lat, r.lon],
        popup=folium.Popup(popup_content, max_width=300),
        icon=folium.Icon(color="blue", icon="car", prefix="fa"),
    ).add_to(cluster)

st.caption(f"{len(df)} vehicles shown. Vehicles sharing the exact same location are grouped in a cluster.")
out = st_folium(m, width=1000, height=500, returned_objects=["all_drawings"], key="latest_map")

# a new rectangle was drawn; save its bbox and rerun with the filter applied
if mode == "Draw on map" and out and out.get("all_drawings"):
    ring = out["all_drawings"][-1]["geometry"]["coordinates"][0]
    lons = [p[0] for p in ring]
    lats = [p[1] for p in ring]
    new_bbox = f"{min(lons)},{min(lats)},{max(lons)},{max(lats)}"
    if new_bbox != st.session_state.get("drawn_bbox"):
        st.session_state["drawn_bbox"] = new_bbox
        st.rerun()

# --- TABLE ---
st.subheader("Latest Pings Table")
st.caption(f"{len(df)} vehicles (one latest ping per vehicle)")
if not df.empty:
    st.dataframe(
        df[["vehicle_id", "plate_number", "ping_id", "ts", "speed_kph"]],
        use_container_width=True,
        hide_index=True,
    )