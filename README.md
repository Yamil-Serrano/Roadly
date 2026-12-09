# Roadly

Roadly is a fleet tracking and geospatial analytics platform. It stores GPS
data from vehicles and provides tools to explore, visualize, and analyze
movement patterns on a map.

> **⚠️ Educational Project Notice:** This repository was created for the course **CIIC4060/ICOM5016 (Fall 2026)**. The live cloud services (Render, PostgreSQL) were educational resources created by the team and **may no longer be active**. As a result, the live links and database credentials provided below might not work. All code, documentation, and datasets are provided purely for educational purposes. Feel free to use this project as inspiration or reference for **YOUR OWN WORK**.

The platform supports:

- Tracking vehicle locations over time.
- Registering trips between two points with distance.
- Assigning vehicles to drivers with time ranges.
- Modeling road segments and parking areas as geospatial features.
- Analyzing movement, speed, and stops across a fleet.


## Demo Screenshot
<img width="1883" height="929" alt="Screenshot 2026-12-09 190520" src="https://github.com/user-attachments/assets/bd3826cb-c936-48b0-a7a9-3f04ce1a45ff" />


## Documentation

The project was built in three phases. Detailed documentation for each phase can be found here:

| Phase | Description |
| :--- | :--- |
| **[`Phase 1`](docs/phase1.md)** | Database schema + ETL from Parquet files |
| **[`Phase 2`](docs/phase2.md)** | REST API exposing the data |
| **[`Phase 3`](docs/phase3.md)** | Web dashboard with maps and charts |

 **Architecture Note:** The project follows a strict **Model-View-Controller (MVC)** architecture. The Streamlit frontend (View) communicates exclusively with the FastAPI REST API (Controller), which in turn executes raw SQL queries against the PostgreSQL/PostGIS database (Model). The frontend never accesses the database directly.


## Database Credentials

The production database is hosted on **Render**.

| Field | Value |
|---|---|
| Host | `dpg-db78sr2j9qps73bgkq5g-a.ohio-postgres.render.com` |
| Port | `5432` |
| Database | `roadly_db` |
| User | `roadly` |
| Password | `LdZe2UfgNRdpEJSxqhkweHR8hXsqv9uE` |
| Webservice Link (API) | https://roadly-m6ve.onrender.com/docs# |
| Frontend Link (UI) | https://roadly-frontend.onrender.com/ |

These credentials correspond to the production database populated with the dataset from Phase I, II, and III.

## Deployment

All three components of Roadly are deployed on Render

- **Database:**  PostgreSQL 17 with PostGIS
- **Backend:** FastAPI
- **Frontend:** Streamlit 

Both web services use pip install -r requirements.txt as their build command. 

**Backend Start Command:**

```bash
uvicorn main:app --app-dir backend --host 0.0.0.0 --port $PORT
```

**Frontend Start Command:**

```bash
streamlit run web_application/app.py --server.address 0.0.0.0 --server.port $PORT
```

## Environment Variables

| Variable | Description |
|---|---|
| `DB_HOST` | PostgreSQL database host |
| `DB_PORT` | PostgreSQL database port |
| `DB_NAME` | Database name |
| `DB_USER` | Database username |
| `DB_PASSWORD` | Database password |
| `API_URL` | REST API base URL used by the frontend |
| `PORT` | Service port provided by Render |


## Testing

To test the application, access the deployed frontend, register an
account, and log in. Navigate through the available pages to test
the maps, bounding box filters, data tables, vehicle breadcrumbs,
and daily ping chart.

The REST API can also be tested directly through Swagger UI.


## License

The source code in this repository is licensed under the MIT License.
See the [LICENSE](LICENSE) file for details.

## Data Attribution

The Parquet files in `phase1_official_dataset/` were provided by the course
CIIC4060/ICOM5016 (Fall 2026) for educational purposes only. They are included here to make this project self-contained and reproducible.
They are not authored by the team and are not covered by the MIT License that applies to the source code of this repository.
