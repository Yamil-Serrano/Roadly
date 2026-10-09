import pandas as pd
from tabulate import tabulate
from pathlib import Path
import os

# Colores ANSI
RESET = "\033[0m"
YELLOW = "\033[93m"
GREEN = "\033[92m"
RED = "\033[91m"

path_name = Path("phase1_official_dataset")
# look for all parquet files and sort them in alphabetical order
parquet_files = sorted(path_name.glob("*.parquet"))

os.system("clear")


quit_program = False


def get_info(file_location):
    # cleaning the terminal
    os.system("clear")

    # reading parquet
    df = pd.read_parquet(file_location)

    # replace long WKB hex with a short label for display
    for col in ['geom', 'start_geom', 'end_geom']:
        df[col] = 'GEOM (Hex)'

    # Basic info
    print("\n"+("-" * 70))
    print(f"{GREEN}File: {file_location}{RESET}")
    print("-" * 70)
    print(f"\nData types:")
    print(df.dtypes)
    print(f"\nFirst 10 rows:")
    print((tabulate(df.head(10), headers="keys", tablefmt="psql", showindex=False))+"\n")

while not quit_program:
    # options
    print(f"{YELLOW}     PARQUET DATA VIEWER{RESET}")
    print("-" * 30 +"\n")
    for i, archivo in enumerate(parquet_files, start=1):
        print(f"  {i}. {archivo.stem}")
    print(f"  q. Quit\n\n{YELLOW}Select a parquet file to view\nits information or 'q' to quit.{RESET}")

    user_input = input("\nOption: ").strip().lower()

    if user_input == 'q':
        os.system("clear")
        quit_program = True
    elif user_input.isdigit():
        indice = int(user_input) - 1
        if 0 <= indice < len(parquet_files):
            file_location = parquet_files[indice]
            get_info(file_location)
        else:
            os.system("clear")
            print(f"\n{RED}Invalid option. Please select a valid number or 'q' to quit.{RESET}\n")
            continue
    