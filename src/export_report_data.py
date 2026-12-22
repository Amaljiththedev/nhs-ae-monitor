"""Save the view results as CSV files for Power BI to read.

The sums stay in SQL; Power BI only has to show them.
"""
import csv

from db import ROOT, connect

QUERIES = {
    "kpi_monthly": """
        SELECT k.period, k.org_code, k.att_type1, k.over4_type1, k.att_all, k.over4_all, k.dta_12h_plus,
               t.pct_4h_type1_12m / 100 AS pct_4h_type1_12m
        FROM v_monthly_kpi k JOIN v_trend t USING (period, org_code)
        WHERE k.parent_org = 'NHS ENGLAND NORTH WEST' AND k.att_type1 > 0
        ORDER BY k.period, k.org_code""",
    # Some trusts change name over time, so use the latest name for every month.
    "trusts": """
        SELECT DISTINCT ON (org_code) org_code,
               REPLACE(REPLACE(REPLACE(INITCAP(
                   REGEXP_REPLACE(org_name, ' NHS (FOUNDATION )?TRUST$', '')),
                   '''S', '''s'), ' And ', ' and '), ' Of ', ' of ') AS trust
        FROM v_north_west_rank
        ORDER BY org_code, period DESC""",
    "data_checks": """
        SELECT period, CASE check_name
                   WHEN 'columns_not_matching_total' THEN 'Hospitals add up to the NHS total'
                   WHEN 'missing_names' THEN 'No missing names'
                   WHEN 'negative_numbers' THEN 'No negative numbers'
                   WHEN 'over4_above_attendances' THEN 'Never more long waits than patients'
                   WHEN 'repeated_providers' THEN 'No hospital listed twice'
                   ELSE check_name END AS check_name,
               problem_rows
        FROM ae_check ORDER BY period, check_name""",
    "source_files": """
        SELECT period, MIN(source_file) AS source_file, COUNT(*) AS providers,
               CASE WHEN MIN(source_file) ILIKE '%revised%' THEN 1 ELSE 0 END AS is_revised
        FROM ae_monthly GROUP BY period ORDER BY period""",
}

if __name__ == "__main__":
    folder = ROOT / "data" / "report"
    folder.mkdir(exist_ok=True)
    with connect() as conn:
        for name, sql in QUERIES.items():
            result = conn.execute(sql)
            rows = result.fetchall()
            with open(folder / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([column.name for column in result.description])
                writer.writerows(rows)
            print(f"{name}.csv: {len(rows)} rows")
