import os
import sys
import pandas as pd
from psycopg import rows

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

# panda is pd
def load_table(table_name):
    # df gets all the argument titles and we save them in the insert query format
    df = pd.read_parquet(f"phase1_official_dataset/{table_name}.parquet")
    columns = list(df.columns)
    # then we create a list of value types for the insert query, handling geometry columns specially
    columns_str = ", ".join(columns)
    types_str = []
    for arg in columns:
        match arg:
            case "geom" | "start_geom" | "end_geom":
                types_str.append(f"ST_GeomFromEWKB(decode(%s, 'hex'))")
            case _:
                types_str.append("%s")
    # then we create the insert query string, using the table name and the columns and types strings we created above
    query = f"""
    insert into 
    {table_name} ({columns_str})
    values ({', '.join(types_str)})
    ;
    """
    # then we get the values we want to insert from the dataframe
    rows = [tuple(r) for r in df.itertuples(index=False, name=None)]
    # then we execute the insert query for each row in the dataframe

    with get_connection() as conn:
        with conn.cursor() as cur:
            for row in rows:
                cur.execute(query, row)
        conn.commit()

def main():
    clear_screen()

    # connect to the database (handled by database_selector)
    if not connect_to_database():
        print("ETL aborted: could not connect to the database.")
        sys.exit(1)

    for table in TABLES:
        load_table(table)

    print("All parquet files loaded successfully.")

if __name__ == "__main__":
    main()
