import os
import streamlit as st
import pandas as pd
import requests
import folium
from folium.plugins import Draw
from streamlit_folium import st_folium

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="Parking Areas", layout="wide")

st.title("Parking Areas")
st.markdown("Explore and filter parking areas in the area.")

# --- SIDEBAR: BBOX FILTER ---
st.sidebar.header("Bounding Box Filter")
st.sidebar.markdown("Adjust the coordinates to filter the map and the table.")
mode = st.sidebar.radio("Filter mode", ["None", "Manual coordinates", "Draw on map"], index=0)

bbox = None
if mode == "Manual coordinates":
    min_lon = st.sidebar.number_input("Min Longitude", value=-67.15, format="%.6f")
    min_lat = st.sidebar.number_input("Min Latitude", value=18.15, format="%.6f")
    max_lon = st.sidebar.number_input("Max Longitude", value=-67.00, format="%.6f")
    max_lat = st.sidebar.number_input("Max Latitude", value=18.25, format="%.6f")
    if min_lon >= max_lon or min_lat >= max_lat:
        st.sidebar.error("Min values must be smaller than max values.")
        st.stop()
    bbox = f"{min_lon},{min_lat},{max_lon},{max_lat}"
elif mode == "Draw on map":
    bbox = st.session_state.get("parking_drawn_bbox")
    if bbox is None:
        st.sidebar.info("Use the rectangle tool on the map (top-left toolbar) to select an area.")
    if st.sidebar.button("Clear selection"):
        st.session_state.pop("parking_drawn_bbox", None)
        st.session_state["parking_map_version"] = st.session_state.get("parking_map_version", 0) + 1
        st.rerun()

# --- API REQUEST ---
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000/api/v1")

@st.cache_data(ttl=60, show_spinner=False)
def fetch_parking_areas(bbox, page_size=5000):
    items, offset = [], 0
    while True:
        params = {"limit": page_size, "offset": offset}
        if bbox:
            params["bbox"] = bbox
        r = requests.get(f"{API_URL}/parking-areas/geojson", params=params, timeout=90)
        r.raise_for_status()
        page = r.json()["items"]
        items += page
        if len(page) < page_size:
            return items
        offset += page_size

with st.spinner("Fetching parking areas from the API..."):
    try:
        areas = fetch_parking_areas(bbox)
    except Exception as e:
        st.error(f"Failed to fetch data: {e}")
        st.stop()

# --- FILTER DATA ---
# The API applies the bbox filter. Use the same features for the map and table.
filtered_features = [
    {
        "type": "Feature",
        "geometry": area["geom"],
        "properties": {k: v for k, v in area.items() if k != "geom"},
    }
    for area in areas
    if area["geom"]
]

# --- DISPLAY MAP ---
st.subheader("Interactive Map")

center_lat, center_lon = 18.20, -67.14
if bbox:
    b = [float(x) for x in bbox.split(",")]
    center_lat, center_lon = (b[1] + b[3]) / 2, (b[0] + b[2]) / 2

m = folium.Map(location=[center_lat, center_lon], zoom_start=12, tiles="OpenStreetMap")

if mode == "Draw on map":
    Draw(
        export=False,
        draw_options={"rectangle": True, "polyline": False, "polygon": False,
                      "circle": False, "marker": False, "circlemarker": False},
        edit_options={"edit": False, "remove": False},
    ).add_to(m)

map_features = {
    "type": "FeatureCollection",
    "features": filtered_features,
}

if filtered_features:
    folium.GeoJson(
        map_features,
        style_function=lambda feature: {"color": "blue", "weight": 2, "fillOpacity": 0.5},
        popup=folium.GeoJsonPopup(
            fields=["parking_area_id", "capacity"],
            aliases=["Parking Area ID:", "Capacity:"],
        ),
    ).add_to(m)

out = st_folium(
    m, width=1000, height=500, returned_objects=["all_drawings"],
    key=f"parking_map_{st.session_state.get('parking_map_version', 0)}",
)

# Save the bbox of a newly drawn rectangle and rerun with the filter applied.
if mode == "Draw on map" and out and out.get("all_drawings"):
    ring = out["all_drawings"][-1]["geometry"]["coordinates"][0]
    lons = [p[0] for p in ring]
    lats = [p[1] for p in ring]
    new_bbox = f"{min(lons)},{min(lats)},{max(lons)},{max(lats)}"
    if new_bbox != st.session_state.get("parking_drawn_bbox"):
        st.session_state["parking_drawn_bbox"] = new_bbox
        st.rerun()

# --- DISPLAY TABLE ---
st.subheader("Data Table")
st.markdown(f"Showing **{len(filtered_features)}** parking areas in the selected area.")

if filtered_features:
    table_data = []
    for f in filtered_features:
        props = f["properties"]
        table_data.append({
            "Parking Area ID": props.get("parking_area_id"),
            "Name": props.get("name"),
            "Capacity": props.get("capacity"),
        })

    df = pd.DataFrame(table_data)
    st.dataframe(df, use_container_width=True, hide_index=True)
else:
    st.warning("No parking areas found in this area. Try adjusting the Bounding Box coordinates.")
