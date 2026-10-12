import os
import sys
import pandas as pd

from database_selector import connect_to_database, get_connection, clear_screen


# All Parquet files (without extension), in dependency order
TABLES = [
    "vehicle_kind",
    "fuel_type",
    "vehicle_status",
    "driver",
    "road_segment",
    "parking_area",
    "vehicle_type",
    "vehicle",
    "location_ping",
    "trip",
    "vehicle_assignment",
]

# Columns that hold EWKB hex geometries (across all tables)
GEOM_COLUMNS = {"geom", "start_geom", "end_geom"}

DATA_DIR = "phase1_official_dataset"


# ETL functions here:


def main():
    clear_screen()

    # connect to the database (handled by database_selector)
    if not connect_to_database():
        print("ETL aborted: could not connect to the database.")
        sys.exit(1)

    # load each table
    # for table in TABLES:


main()