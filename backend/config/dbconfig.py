import os
from dotenv import load_dotenv
from pathlib import Path

# True  = Use the local database (.env.local)
# False = Use the default Render database settings (hardcoded)
run_local = True 

# tries to load .env.local
env_path = Path(__file__).resolve().parents[2] / "envs" / ".env.local"
if env_path.exists() and run_local:
    load_dotenv(env_path, override=True)

# if run_local is False, or if the .env.local file doesn't exist,
# it will use the default Render database settings (hardcoded)
PG_DB_CONFIG = {
    "host": os.getenv("DB_HOST", "dpg-db78sr2j9qps73bgkq5g-a.ohio-postgres.render.com"),
    "port": os.getenv("DB_PORT", "5432"),
    "dbname": os.getenv("DB_NAME", "roadly_db"),
    "user": os.getenv("DB_USER", "roadly"),
    "password": os.getenv("DB_PASSWORD", "LdZe2UfgNRdpEJSxqhkweHR8hXsqv9uE")
}

POOL_CONFIG = {
    "minconn": 1,
    "maxconn": 10
}