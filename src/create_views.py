"""Create or update the reporting views."""
from db import ROOT, connect

if __name__ == "__main__":
    with connect() as conn:
        conn.execute((ROOT / "sql" / "02_views.sql").read_text(encoding="utf-8"))
    print("Views ready")
