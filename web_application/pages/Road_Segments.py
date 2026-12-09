import os
import streamlit as st
import pandas as pd
import requests
import folium
from folium.plugins import Draw
from streamlit_folium import st_folium

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="Road Segments", layout="wide")

st.title("Road Segments")
st.markdown("Explore and filter road segments in the area.")

# --- SIDEBAR: BBOX FILTER ---
st.sidebar.header("Bounding Box Filter")
st.sidebar.markdown("Adjust the coordinates to filter the map and the table.")
mode = st.sidebar.radio("Filter mode", ["None", "Manual coordinates", "Draw on map"], index=0) # default to "None"

bbox = None
if mode == "Manual coordinates":
    # Default coordinates for Mayagüez area
    min_lon = st.sidebar.number_input("Min Longitude", value=-67.15, format="%.6f")
    min_lat = st.sidebar.number_input("Min Latitude", value=18.15, format="%.6f")
    max_lon = st.sidebar.number_input("Max Longitude", value=-67.00, format="%.6f")
    max_lat = st.sidebar.number_input("Max Latitude", value=18.25, format="%.6f")
    if min_lon >= max_lon or min_lat >= max_lat:
        st.sidebar.error("Min values must be smaller than max values.")
        st.stop()
    bbox = f"{min_lon},{min_lat},{max_lon},{max_lat}"
elif mode == "Draw on map":
    bbox = st.session_state.get("road_drawn_bbox")
    if bbox is None:
        st.sidebar.info("Use the rectangle tool on the map (top-left toolbar) to select an area.")
    if st.sidebar.button("Clear selection"):
        st.session_state.pop("road_drawn_bbox", None)
        st.rerun()

# --- API REQUEST ---
# Fetch data from the API (set the API_URL environment variable for the cloud; local by default)
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000/api/v1")

@st.cache_data(ttl=60, show_spinner=False)
def fetch_road_segments(bbox, page_size=5000): #incrementing the page size to 5000 to fetch more data at once
    items, offset = [], 0
    while True:
        params = {"limit": page_size, "offset": offset}
        if bbox:
            params["bbox"] = bbox
        r = requests.get(f"{API_URL}/road-segments", params=params, timeout=90)
        r.raise_for_status()
        page = r.json()["items"]
        items += page
        if len(page) < page_size:
            return items
        offset += page_size

with st.spinner("Fetching road segments from the API..."):
    try:
        segments = fetch_road_segments(bbox)
    except Exception as e:
        st.error(f"Failed to fetch data: {e}")
        st.stop()

# --- FILTER DATA ---
# The bbox filter is applied by the API (ST_Intersects), so here we only reshape
# the returned segments into GeoJSON-like features for the map and the table
filtered_features = [
    {
        "type": "Feature",
        "geometry": seg["geom"],
        "properties": {k: v for k, v in seg.items() if k != "geom"},
    }
    for seg in segments
    if seg["geom"]
]

# --- DISPLAY MAP ---
st.subheader("Interactive Map")

# Center the map
center_lat, center_lon = 18.20, -67.14
if bbox:
    b = [float(x) for x in bbox.split(",")]
    center_lat, center_lon = (b[1] + b[3]) / 2, (b[0] + b[2]) / 2

# Create the Folium map
m = folium.Map(location=[center_lat, center_lon], zoom_start=12, tiles="OpenStreetMap")

if mode == "Draw on map":
    Draw(
        export=False,
        draw_options={"rectangle": True, "polyline": False, "polygon": False,
                      "circle": False, "marker": False, "circlemarker": False},
        edit_options={"edit": False},
    ).add_to(m)

# Add filtered features to the map (OLD WAY, SLOW)
# for feature in filtered_features:
#     coords = [(lat, lon) for lon, lat in feature["geometry"]["coordinates"]]
#     props = feature["properties"]
    
#     # Create a popup with the street name and speed limit
#     popup_content = f"""
#     <b>Street:</b> {props.get('name', 'Unknown')}<br>
#     <b>Speed Limit:</b> {props.get('speed_limit_kph', 'N/A')} kph
#     """
    
#     folium.PolyLine(
#         locations=coords,
#         color="blue",
#         weight=4,
#         opacity=0.7,
#         popup=folium.Popup(popup_content, max_width=250)
#     ).add_to(m)

# Add filtered features to the map (a single GeoJSON layer is much faster than thousands of PolyLines)
map_features = {
    "type": "FeatureCollection",
    "features": [
        {
            "type": "Feature",
            "geometry": f["geometry"],
            "properties": {
                "name": f["properties"].get("name") or "Unknown",
                "speed_limit_kph": f["properties"].get("speed_limit_kph"),
            },
        }
        for f in filtered_features
    ],
}

# Create a popup with the street name and speed limit
if filtered_features:
    folium.GeoJson(
        map_features,
        style_function=lambda feature: {"color": "blue", "weight": 4, "opacity": 0.7},
        popup=folium.GeoJsonPopup(
            fields=["name", "speed_limit_kph"],
            aliases=["Street:", "Speed Limit (kph):"],
        ),
    ).add_to(m)

# Render the map in Streamlit
out = st_folium(m, width=1000, height=500, returned_objects=["all_drawings"], key="road_map")

# a new rectangle was drawn; save its bbox and rerun with the filter applied
if mode == "Draw on map" and out and out.get("all_drawings"):
    ring = out["all_drawings"][-1]["geometry"]["coordinates"][0]
    lons = [p[0] for p in ring]
    lats = [p[1] for p in ring]
    new_bbox = f"{min(lons)},{min(lats)},{max(lons)},{max(lats)}"
    if new_bbox != st.session_state.get("road_drawn_bbox"):
        st.session_state["road_drawn_bbox"] = new_bbox
        st.rerun()

# --- DISPLAY TABLE ---
st.subheader("Data Table")
st.markdown(f"Showing **{len(filtered_features)}** road segments in the selected area.")

if filtered_features:
    # Create a DataFrame for the table
    table_data = []
    for f in filtered_features:
        props = f["properties"]
        table_data.append({
            "Road ID": props.get("road_id"),
            "Street Name": props.get("name"),
            "Speed Limit (kph)": props.get("speed_limit_kph"),
            "Direction": props.get("direction"),
            "Is Oneway": props.get("is_oneway")
        })
    
    df = pd.DataFrame(table_data)
    st.dataframe(df, use_container_width=True, hide_index=True)
else:
    st.warning("No road segments found in this area. Try adjusting the Bounding Box coordinates.")