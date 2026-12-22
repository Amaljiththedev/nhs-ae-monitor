"""Load every monthly file into PostgreSQL. Safe to run again.

Each month is replaced as a whole, in one transaction. So a re-run never
creates duplicates, and a revised file fully replaces the old figures.
"""
from checks import CHECKS
from db import ROOT, connect
from read_file import COLUMNS, read_file

FIELDS = list(COLUMNS.values()) + ["source_file"]


def replace_month(conn, table, df, period):
    conn.execute(f"DELETE FROM {table} WHERE period = %s", (period,))
    marks = ", ".join(["%s"] * len(FIELDS))
    sql = f"INSERT INTO {table} ({', '.join(FIELDS)}) VALUES ({marks})"
    with conn.cursor() as cur:
        cur.executemany(sql, df[FIELDS].astype(object).values.tolist())


def main():
    months = {}
    for path in sorted((ROOT / "data" / "raw").glob("*.csv")):
        providers, total = read_file(path)
        period = providers["period"].iloc[0]
        if period in months:
            raise SystemExit(f"Two files for {period}: {months[period][0].name} and {path.name}. Keep one.")
        months[period] = (path, providers, total)

    with connect() as conn:
        conn.execute((ROOT / "sql" / "01_tables.sql").read_text(encoding="utf-8"))
        for period, (path, providers, total) in sorted(months.items()):
            results = {check.__name__: check(providers, total) for check in CHECKS}
            with conn.transaction():
                for table, df in (("ae_monthly", providers), ("ae_published_total", total)):
                    replace_month(conn, table, df.assign(source_file=path.name), period)
                conn.execute("DELETE FROM ae_check WHERE period = %s", (period,))
                for name, count in results.items():
                    conn.execute("INSERT INTO ae_check VALUES (%s, %s, %s)", (period, name, count))
            problems = {name: count for name, count in results.items() if count}
            print(f"{period:%b %Y}  {len(providers)} providers  {problems or 'all checks passed'}")
        rows, loaded = conn.execute("SELECT count(*), count(DISTINCT period) FROM ae_monthly").fetchone()
    print(f"Done: {rows} rows, {loaded} months")


if __name__ == "__main__":
    main()
