# Phase 1 — Database Schema and ETL

## Overview

Phase I focuses on building the database and loading the course-provided
datasets through an ETL pipeline. The goal is to:

- Design and create the database schema in **PostgreSQL 17 + PostGIS 3.5**.
- Build an **ETL pipeline in Python** that reads Parquet files and loads them
  into the database **exactly as they are**, without any transformations
  beyond the natural conversion to the correct SQL types.
- Ensure all spatial geometries are stored in **WGS84 (SRID 4326)**.

The output of this phase is a fully populated database that will later be
exposed through a REST API (Phase II) and consumed by a web dashboard
(Phase III).

## Approach

The project follows the **Model–View–Controller (MVC)** architecture:

- **Model** — the database and the business logic that accesses it. All data
  access is done with **direct SQL**.
- **Controller** — a REST API (planned for Phase II) that mediates between the
  client and the database.
- **View** — a web dashboard (planned for Phase III) that consumes the API.
  The client never interacts with the database directly.

Phase I covers the **Model** layer only.

## Requirements

- **PostgreSQL 17.x**
- **PostGIS 3.5**
- **SRID 4326 (WGS84)**
- **Python 3.13+**
- **Docker** (local development)

## Data Source

The input data comes from the course, provided as a set of **Parquet files**.
Each file represents one entity of the system, covering vehicles, drivers,
GPS pings, road segments, parking areas, trips, and related classifications.

Parquet was chosen by the course as the input format because it is compact,
columnar, and optimized for analytics. The ETL must read from these files
directly, without intermediate conversions.

Geometries inside the Parquet files are encoded as **WKB hex strings**. The
ETL decodes them with PostGIS functions so they are stored natively as
spatial types in the database, preserving their coordinates and SRID exactly.

## What This Phase Delivers

By the end of Phase I, the project has:

- A complete database schema, created from a single SQL script.
- All entities loaded with the data provided by the course, matching the
  original files row by row.
- A working ETL pipeline that can be re-run to reload the data.
- A local development environment that mirrors the production setup on Render.

## Parquet Reader Tool

Before loading the Parquet files into the database, the team built a small
tool to inspect them. It is located at `src/Parquet Reader (Tool)/` and
allows browsing each Parquet file interactively.

The tool shows:

- Row and column counts.
- Data types of each column.
- The first 10 rows in a formatted table.

## Notes

- No data transformations beyond the natural conversion to SQL types.
- The schema follows the Table Diagram provided by the course exactly.