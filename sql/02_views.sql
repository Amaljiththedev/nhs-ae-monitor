-- 1. The basic numbers: one row per provider per month.
-- Booked appointments are included, because that is how NHS England gets its headline figures.
CREATE OR REPLACE VIEW v_monthly_kpi AS
WITH added_up AS (
    SELECT
        period, org_code, org_name, parent_org,
        att_type1 + booked_type1         AS att_type1,
        over4_type1 + over4_booked_type1 AS over4_type1,
        att_type1 + att_type2 + att_other
            + booked_type1 + booked_type2 + booked_other AS att_all,
        over4_type1 + over4_type2 + over4_other
            + over4_booked_type1 + over4_booked_type2 + over4_booked_other AS over4_all,
        dta_12h_plus
    FROM ae_monthly
)
SELECT
    *,
    -- NULLIF turns 0 into NULL, so providers with no patients do not cause a divide-by-zero error.
    100.0 * (att_type1 - over4_type1) / NULLIF(att_type1, 0) AS pct_4h_type1,
    100.0 * (att_all - over4_all) / NULLIF(att_all, 0)       AS pct_4h_all
FROM added_up;

-- 2. Trend: change since last month, and a 12-month rolling figure.
CREATE OR REPLACE VIEW v_trend AS
WITH looked_back AS (
    SELECT
        *,
        LAG(period)       OVER by_provider AS previous_period,
        LAG(pct_4h_type1) OVER by_provider AS previous_pct,
        COUNT(*)          OVER last_12     AS months_in_window,
        SUM(att_type1)    OVER last_12     AS att_12m,
        SUM(over4_type1)  OVER last_12     AS over4_12m
    FROM v_monthly_kpi
    WINDOW
        by_provider AS (PARTITION BY org_code ORDER BY period),
        last_12     AS (PARTITION BY org_code ORDER BY period
                        RANGE BETWEEN INTERVAL '11 months' PRECEDING AND CURRENT ROW)
)
SELECT
    period, org_code, org_name, parent_org, pct_4h_type1,
    -- Only compare when the earlier row really is last month, not an older one.
    CASE WHEN previous_period = period - INTERVAL '1 month'
         THEN pct_4h_type1 - previous_pct END AS change_points,
    -- Only show a rolling figure when all 12 months are there.
    CASE WHEN months_in_window = 12
         THEN 100.0 * (att_12m - over4_12m) / NULLIF(att_12m, 0) END AS pct_4h_type1_12m
FROM looked_back;

-- 3. North West ranking among providers with a main (Type 1) A&E.
CREATE OR REPLACE VIEW v_north_west_rank AS
SELECT
    period, org_code, org_name, att_type1, pct_4h_type1, dta_12h_plus,
    RANK()   OVER (PARTITION BY period ORDER BY pct_4h_type1 DESC) AS nw_rank,
    COUNT(*) OVER (PARTITION BY period)                            AS nw_providers
FROM v_monthly_kpi
WHERE parent_org = 'NHS ENGLAND NORTH WEST'
  AND att_type1 > 0;

-- 4. Regional figure: add up patients first, then divide.
CREATE OR REPLACE VIEW v_region_monthly AS
SELECT
    period, parent_org,
    SUM(att_type1)    AS att_type1,
    SUM(dta_12h_plus) AS dta_12h_plus,
    100.0 * (SUM(att_type1) - SUM(over4_type1)) / NULLIF(SUM(att_type1), 0) AS pct_4h_type1
FROM v_monthly_kpi
GROUP BY period, parent_org;
