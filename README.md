# Roadly

Roadly is a fleet tracking and geospatial analytics platform. It stores GPS
data from vehicles and provides tools to explore, visualize, and analyze
movement patterns on a map.

The platform supports:

- Tracking vehicle locations over time.
- Registering trips between two points with distance.
- Assigning vehicles to drivers with time ranges.
- Modeling road segments and parking areas as geospatial features.
- Analyzing movement, speed, and stops across a fleet.


## Project Status

| Phase | Description | Status |
|---|---|---|
| **[`Phase 1`](docs/phase1.md)** | Database schema + ETL from Parquet files | Done |
| **[`Phase 2`](docs/phase2.md)** | REST API exposing the data | In progress |
| **Phase 3** | Web dashboard with maps and charts | Planned |


## Database Credentials

The production database is hosted on **Render**.

| Field | Value |
|---|---|
| Host | `dpg-db78sr2j9qps73bgkq5g-a.ohio-postgres.render.com` |
| Port | `5432` |
| Database | `roadly_db` |
| User | `roadly` |
| Password | `LdZe2UfgNRdpEJSxqhkweHR8hXsqv9uE` |
| Webservice Link | `https://roadly-m6ve.onrender.com/docs#` |

These credentials correspond to the production database populated with the dataset from Phase I.

## License

The source code in this repository is licensed under the MIT License.
See the [LICENSE](LICENSE) file for details.

## Data Attribution

The Parquet files in `phase1_official_dataset/` were provided by the course
CIIC4060/ICOM5016 (Fall 2026) for educational purposes only. They are included here to make this project self-contained and reproducible.
They are not authored by the team and are not covered by the MIT License that applies to the source code of this repository.
