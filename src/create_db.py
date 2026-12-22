"""Create the nhs_ae database if it is not there yet. Safe to run again."""
from db import connect

DB_NAME = "nhs_ae"

# CREATE DATABASE cannot run inside a transaction, so autocommit is needed.
with connect(dbname="postgres", autocommit=True) as conn:
    found = conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DB_NAME,)).fetchone()
    if not found:
        conn.execute(f"CREATE DATABASE {DB_NAME}")

with connect() as conn:
    name, version = conn.execute("SELECT current_database(), version()").fetchone()

print("Already there:" if found else "Created:", name)
print("Server:", version.split(",")[0])
