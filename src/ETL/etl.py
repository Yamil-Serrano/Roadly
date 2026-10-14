import sys
import pandas as pd
from pathlib import Path

# Add the project root to sys.path so imports work from any working directory.
# this way the etl.py can be run using the play button in VSCode, or from the terminal, 
# and it will always find the src package

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.database_selector import connect_to_database, get_connection, clear_screen

DATA_DIR = PROJECT_ROOT / "phase1_official_dataset"

# ANSI colors
RESET = "\033[0m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"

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

# ETL functions here:

# panda is pd
def load_table(table_name):
    # df gets all the argument titles and we save them in the insert query format
    df = pd.read_parquet(f"{DATA_DIR}/{table_name}.parquet")
    #Convert NaN / NaT missing values to Python None for storage as SQL NULL
    df = df.astype(object).where(pd.notna(df), None)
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
            cur.execute(f"TRUNCATE TABLE {table_name} CASCADE;") # Truncate clean the tables letting them ready for new data
            cur.executemany(query, rows)
        conn.commit()

def main():
    clear_screen()

    # connect to the database (handled by database_selector)
    if not connect_to_database():
        print("ETL aborted: could not connect to the database.")
        sys.exit(1)

    print(f"{YELLOW}\nWARNING: You are about to run the ETL. This will")
    print("TRUNCATE (Reset) all tables and insert fresh data")
    print("from the original Parquet files.")
    answer = input(f"\nAre you sure you want to continue? (Y/N): {RESET}").strip().upper()
    print()

    if answer != "Y":
        print(f"{RED}\nETL aborted by the user.{RESET}")
        sys.exit(0)

    for table in TABLES:
        print(f"Inserting into: {table}")
        load_table(table)

    print(f"{GREEN}\nAll parquet files loaded successfully.{RESET}\n")
    print("-------------------------------------------------------\n")

if __name__ == "__main__":
    main()

