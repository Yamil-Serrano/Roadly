import os
from pathlib import Path
from dotenv import load_dotenv, version
import psycopg

# ANSI colors
RESET = "\033[0m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
RED = "\033[91m"

def clear_screen():
    os.system("clear" if os.name == "posix" else "cls")

# Load .env from the project root
# Each member of the team should have their own .env file with their 
# own credentials of their local database for prototyping purposes.

def load_env(env_file):
    # Base directory (project root)
    BASE_DIR = Path(__file__).resolve().parent.parent
    env_path = BASE_DIR / "envs" / env_file
    if not env_path.exists():
        clear_screen()
        print(f"{RED}Error: [{env_file}] not found in {BASE_DIR}/envs{RESET}")
        return False
    load_dotenv(env_path, override=True)
    return True


def get_connection():
    return psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
    )


def connect_to_database():
    clear_screen()

    print("-------------------------------------------------------")
    print("Please select the database you want to connect to:")
    print("  1. LOCAL DATABASE  (.env.local)")
    print("  2. CLOUD DATABASE  (.env.render)")
    print("-------------------------------------------------------")

    choice = input("\nEnter your choice: ").strip()

    if choice == "1":
        env_file = ".env.local"
    elif choice == "2":
        env_file = ".env.render"
    else:
        clear_screen()
        print(f"{RED}Invalid choice. Please select 1 or 2.{RESET}")
        return False

    if not load_env(env_file):
        return False

    try:
        clear_screen()
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT version();")
                version = cur.fetchone()[0]
                version_short = version.split(" ")[0] + " " + version.split(" ")[1]

        host = os.getenv("DB_HOST")
        print("-------------------------------------------------------")
        if host == "localhost":
            print(f"{GREEN}Connected to the {BLUE}LOCAL DATABASE{GREEN} successfully!{RESET}")
        else:
            print(f"{GREEN}Connected to the {BLUE}CLOUD DATABASE{GREEN} successfully!{RESET}")
        print(f"{YELLOW}Database version: {version_short}{RESET}\n")
        print("-------------------------------------------------------")
        return True

    except Exception as e:
        print(f"{RED}Error connecting to the database: {e}{RESET}")
        return False
