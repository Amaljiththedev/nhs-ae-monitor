"""Tests for the SQL. The first uses our real data; the rest use a throwaway schema."""
import datetime

import pytest

from db import ROOT, connect
from read_file import NUMBERS


def test_matches_figures_nhs_england_published():
    """Source: NHS England statistical commentary, November 2026."""
    with connect() as conn:
        row = conn.execute("""
            SELECT SUM(att_all), SUM(att_all - over4_all), SUM(att_type1 - over4_type1), SUM(dta_12h_plus),
                   ROUND(100.0 * SUM(att_all - over4_all) / SUM(att_all), 1),
                   ROUND(100.0 * SUM(att_type1 - over4_type1) / SUM(att_type1), 1)
            FROM v_monthly_kpi WHERE period = '2026-11-01'""").fetchone()
    assert [float(v) for v in row] == [2470936, 1803783, 910070, 62535, 73.0, 59.1]


@pytest.fixture
def db():
    conn = connect()
    conn.execute("CREATE SCHEMA view_test")
    conn.execute("SET search_path TO view_test")
    for name in ("01_tables.sql", "02_views.sql"):
        conn.execute((ROOT / "sql" / name).read_text(encoding="utf-8"))
    yield conn
    conn.rollback()  # nothing above is ever saved
    conn.close()


def add(conn, code, year, month, **numbers):
    row = {"period": datetime.date(year, month, 1), "org_code": code, "parent_org": "NHS ENGLAND NORTH WEST",
           "org_name": code, "source_file": "test"} | dict.fromkeys(NUMBERS, 0) | numbers
    conn.execute(f"INSERT INTO ae_monthly ({', '.join(row)}) VALUES ({', '.join(['%s'] * len(row))})", list(row.values()))


def test_change_is_empty_when_a_month_is_missing(db):
    add(db, "AAA", 2026, 1, att_type1=100, over4_type1=50)
    add(db, "AAA", 2026, 2, att_type1=100, over4_type1=40)
    add(db, "AAA", 2026, 4, att_type1=100, over4_type1=30)
    changes = [r[0] for r in db.execute("SELECT change_points FROM v_trend ORDER BY period")]
    assert changes == [None, 10, None]


def test_rolling_figure_needs_12_months_and_adds_patients_first(db):
    for month in range(1, 12):
        add(db, "AAA", 2026, month, att_type1=100, over4_type1=50)
    add(db, "AAA", 2026, 12, att_type1=900, over4_type1=0)
    rolling = [r[0] for r in db.execute("SELECT pct_4h_type1_12m FROM v_trend ORDER BY period")]
    assert rolling[:11] == [None] * 11
    assert rolling[11] == 72.5  # 1,450 of 2,000 patients, not the average of 12 percentages


def test_ranking_skips_providers_without_a_main_ae(db):
    add(db, "AAA", 2026, 1, att_type1=100, over4_type1=50)
    add(db, "BBB", 2026, 1, att_type1=100, over4_type1=20)
    add(db, "CCC", 2026, 1, att_other=100)
    assert db.execute("SELECT org_code, nw_rank FROM v_north_west_rank ORDER BY nw_rank").fetchall() == [("BBB", 1), ("AAA", 2)]
