import streamlit as st

st.set_page_config(page_title="Roadly - Fleet Tracking", layout="wide")
# Home screen
def home():
    st.title("Welcome to Roadly")
    st.write("""
    This is the web interface for the Roadly Fleet Tracking System.
    Here you can visualize geospatial data, track vehicles, and analyze movement patterns.
    """)
    st.info("Please select a page from the sidebar to get started.")

## Page Navigation and Authentication Handling
if not st.session_state.get("user"):
    pages = [st.Page("pages/Authentication.py", title="Authentication")]
else:
    # Pages available to authenticated users
    pages = [
        st.Page(home, title="Home", default=True),
        st.Page("pages/Daily_pings.py"),
        st.Page("pages/Latest_Pings.py"),
        st.Page("pages/Parking_Areas.py"),
        st.Page("pages/Road_Segments.py"),
        st.Page("pages/Vehicle_Breadcrumbs.py"),
    ]

page = st.navigation(pages)

if st.session_state.get("user"):
    if st.sidebar.button("Log out"):
        del st.session_state["user"]
        st.session_state["auth_mode"] = "login"
        st.rerun()

page.run()
## use command: streamlit run app.py to run the application