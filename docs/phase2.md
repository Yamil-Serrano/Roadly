# Phase II — REST API

## Overview

Phase II focuses on developing a REST API that exposes CRUD operations over
the Phase I schema. The goal is to:

- Build a **REST API using FastAPI**.
- Expose endpoints for all 11 entities, returning JSON.
- Handle validation and business rules exactly as specified in the course
  contract.
- Deploy the API and the database to **Render**.


## Approach

The project follows the **Model–View–Controller (MVC)** architecture:

- **Model (DAO)** — Data Access Objects that implement all SQL queries. No
  ORM is used; all access is done with direct SQL.
- **Controller (Handler)** — Python objects that receive requests, execute
  business logic, and return JSON. If a rule is violated, they raise
  `HTTPException`.
- **View** — The FastAPI application itself and the Swagger UI, which the
  client uses to interact with the API.

Phase II covers the **Model** and **Controller** layers.

### Request Flow

For every request, the flow is:

1. **FastAPI / Pydantic** intercepts the request. If the JSON payload has the
   wrong shape or types, Pydantic catches it.
2. **Global Exception Handler** (`main.py`) intercepts Pydantic errors
   (HTTP 422) and transforms them into the specific status codes required
   by the professor (e.g., 400 Bad Request), preventing FastAPI's default
   error from leaking.
3. **Handler** receives the validated payload, applies business rules, and
   calls the DAO.
4. **DAO** executes the raw SQL and returns the result.
5. **Handler** formats the response and returns it to the client.

## Database Migration: Auto-increment Sequences

During Phase I, all tables were populated with IDs explicitly provided by
the Parquet files. For Phase II, the API must generate new IDs automatically
when a `POST` request is received.

Without sequences, the database would not know how to assign an ID to a new
row, causing any `INSERT` to fail. To solve this, a migration script
(`sql/migration_phase2.sql`) was created to:

1. **Create a sequence** for each table (e.g., `parking_area_id_seq`).
2. **Assign the sequence as the default value** for the primary key column
   (e.g., `DEFAULT nextval('parking_area_id_seq')`).
3. **Synchronize the sequence** with the highest existing ID in the table.
   Since IDs from Phase I are sequential, the maximum ID is known, and the
   next `INSERT` will safely start from there, avoiding duplicate key errors.

This migration was executed on both the local Docker database and the
production Render database.

## Endpoints

The API exposes 39 endpoints across 11 tables, following the exact contract
specified by the course. For each table, the following operations are
supported:

- `POST` — Create a new record.
- `GET` — List records (with filters and pagination).
- `GET /{id}` — Retrieve a record by ID.
- `PUT` / `PATCH` — Update a record.
- `DELETE` — Delete a record.

Each endpoint validates input and returns the correct HTTP status codes
(e.g., 201 for creation, 400 for malformed JSON, 404 for missing records,
409 for conflicts, 422 for validation failures).

## What This Phase Delivers

By the end of Phase II, the project has:

- A complete REST API for all 11 tables.
- Full validation of payloads and business rules.
- A production-ready cloud deployment on Render.
- A local development environment that mirrors production.