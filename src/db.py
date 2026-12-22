"""One place that knows how to reach the database."""
from pathlib import Path

import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent


def connect(**overrides):
    """Open a connection. psycopg reads the PG... values that .env provides."""
    load_dotenv(ROOT / ".env")
    return psycopg.connect(**overrides)
