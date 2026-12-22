-- One row = one provider in one month.
CREATE TABLE IF NOT EXISTS ae_monthly (
    period              date    NOT NULL,   -- first day of the month
    org_code            text    NOT NULL,
    parent_org          text    NOT NULL,   -- NHS region
    org_name            text    NOT NULL,
    att_type1           integer NOT NULL,   -- attendances (walk-in and ambulance)
    att_type2           integer NOT NULL,
    att_other           integer NOT NULL,
    booked_type1        integer NOT NULL,   -- booked appointments, counted separately
    booked_type2        integer NOT NULL,
    booked_other        integer NOT NULL,
    over4_type1         integer NOT NULL,   -- more than 4 hours from arrival to leaving
    over4_type2         integer NOT NULL,
    over4_other         integer NOT NULL,
    over4_booked_type1  integer NOT NULL,
    over4_booked_type2  integer NOT NULL,
    over4_booked_other  integer NOT NULL,
    dta_4_12h           integer NOT NULL,   -- wait from decision to admit until admission
    dta_12h_plus        integer NOT NULL,
    adm_type1           integer NOT NULL,   -- emergency admissions
    adm_type2           integer NOT NULL,
    adm_other_ae        integer NOT NULL,
    adm_other           integer NOT NULL,
    source_file         text    NOT NULL,
    loaded_at           timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (period, org_code)
);

-- The TOTAL row from each file, kept apart so it is never counted as a hospital.
CREATE TABLE IF NOT EXISTS ae_published_total (LIKE ae_monthly INCLUDING ALL);

-- Latest result of every check, for page 3 of the dashboard.
CREATE TABLE IF NOT EXISTS ae_check (
    period       date    NOT NULL,
    check_name   text    NOT NULL,
    problem_rows integer NOT NULL,
    PRIMARY KEY (period, check_name)
);
