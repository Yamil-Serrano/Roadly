# Phase III — Web Interface

## Overview

Phase III focuses on developing a web interface that consumes the REST API built in Phase II. The goal is to:

- Build a Streamlit web application deployed in the cloud.
- Provide a user interface for visualizing geospatial data (maps, tables, charts) and managing application data.
- Ensure strict adherence to the Model–View–Controller (MVC) architecture, where the frontend (View) communicates exclusively through the REST API (Controller).
- Deploy all three components (Database, API, and Web Interface) to the cloud.

## Approach

The project maintains the MVC architecture established in the previous phases:

- **Model (DAO):** Implemented in Phase II. Uses direct SQL to access the PostgreSQL/PostGIS database. No ORM is used.
- **Controller (REST API):** Implemented in Phase II. Uses FastAPI to receive HTTP requests, apply business logic, and return JSON.
- **View (Frontend):** The new Streamlit web application. It uses the requests library to make HTTP calls to the REST API. It never connects directly to the database.

### Authentication and Session Management

The application implements a robust authentication flow to protect application data:

- **Login / Sign-up:** Users can register and log in via the Authentication page. The app sends credentials to the login or signup endpoints.
- **Session State:** Upon successful login, the user object is stored in the Streamlit session state.
- **Protected Routes:** The app.py acts as a gatekeeper. If no user is in the session, only the Authentication page is loaded. Once authenticated, the navigation menu reveals the protected pages (maps, tables, charts).

### Geospatial Visualization and Filtering

The application leverages OpenStreetMap and Folium to render interactive maps. To meet the requirements, the following features were implemented:

- **BBox Filtering:** Users can filter map data using manual coordinate inputs or by drawing a bounding box directly on the map. The frontend passes the bbox parameter to the API, ensuring the map and the table display the exact same records.
- **Popups:** Clicking on a map feature (e.g., a parking area, a road segment, or a vehicle ping) displays a popup with the required attributes (e.g., ID, capacity, street name, speed limit).
- **Marker Clustering:** For the Latest Vehicle Pings map, MarkerCluster is used to group overlapping vehicles and prevent UI clutter.

### Data Handling and Performance

- **Pagination:** To ensure the frontend retrieves all records (e.g., all road segments) without overwhelming the API, the app uses a pagination loop (limit and offset) to fetch data in batches.
- **Caching:** The st.cache_data decorator is used to cache API responses. This prevents unnecessary API calls and improves performance when users interact with the UI.
- **Handling Empty States:** The frontend gracefully handles API responses that return HTTP 204 (No Content) or empty lists (e.g., a vehicle with no pings). The UI displays No data instead of crashing.

## Required Functionality Implemented

The web interface successfully implements all the mandatory features:

1.  **Sign-up / Login:** Fully functional via the REST API, persisting users in the cloud database.
2.  **Parking Areas:** Interactive map with BBox filtering, popups (ID and capacity), and a synchronized data table.
3.  **Road Segments:** Interactive map with BBox filtering, popups (street name and speed limit), and a synchronized data table.
4.  **Latest Vehicle Pings:** Displays only the most recent ping per vehicle. Includes a map with clustering, BBox filtering, and a table showing the exact same latest pings.
5.  **Vehicle Breadcrumbs:** Given a vehicle ID and a time range, the app retrieves the vehicle's pings and displays the breadcrumb trail on a map, along with the associated Trip ID.
6.  **Daily Ping Count:** A bar chart displaying the number of pings recorded per day, computed from the project dataset via the API.

## Cloud Deployment

All three components are deployed and operational in the cloud using Render:

- **PostgreSQL/PostGIS Database:** Hosted on Render, containing the dataset from Phase I.
- **REST API:** Hosted on Render, communicating with the cloud database.
- **Streamlit Web Application:** Hosted on Render, communicating exclusively with the cloud REST API.

## Database Changelog

Phase III introduces the following database changes:

- Created the `users` table to support user registration and authentication.
- Created the `user_id_seq` sequence for automatic user ID generation.
- Added `user_id` as the primary key.
- Added `email` with a unique and non-null constraint.
- Added `password_hash` to store Argon2id password hashes.

These changes are implemented in `sql/migration_phase3_auth.sql`
and were applied to both the local and production databases.

New user records are created through the REST API during registration.
The existing project tables and dataset remain unchanged by this migration.

## What This Phase Delivers

By the end of Phase III, the project has:

- A fully functional, cloud-hosted Streamlit Web Application.
- Complete integration between the frontend, the REST API, and the PostgreSQL/PostGIS database.
- A user interface that supports authentication, geospatial visualization, data filtering (BBox), and data analysis (charts).
- A production-ready environment where all three layers are accessible via public URLs.