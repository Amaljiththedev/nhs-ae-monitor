"""Turn one NHS England CSV into a clean table."""
import pandas as pd

# NHS heading -> our short column name, in file order.
COLUMNS = {
    "Period": "period",
    "Org Code": "org_code",
    "Parent Org": "parent_org",
    "Org name": "org_name",
    "A&E attendances Type 1": "att_type1",
    "A&E attendances Type 2": "att_type2",
    "A&E attendances Other A&E Department": "att_other",
    "A&E attendances Booked Appointments Type 1": "booked_type1",
    "A&E attendances Booked Appointments Type 2": "booked_type2",
    "A&E attendances Booked Appointments Other Department": "booked_other",
    "Attendances over 4hrs Type 1": "over4_type1",
    "Attendances over 4hrs Type 2": "over4_type2",
    "Attendances over 4hrs Other Department": "over4_other",
    "Attendances over 4hrs Booked Appointments Type 1": "over4_booked_type1",
    "Attendances over 4hrs Booked Appointments Type 2": "over4_booked_type2",
    "Attendances over 4hrs Booked Appointments Other Department": "over4_booked_other",
    "Patients who have waited 4-12 hs from DTA to admission": "dta_4_12h",
    "Patients who have waited 12+ hrs from DTA to admission": "dta_12h_plus",
    "Emergency admissions via A&E - Type 1": "adm_type1",
    "Emergency admissions via A&E - Type 2": "adm_type2",
    "Emergency admissions via A&E - Other A&E department": "adm_other_ae",
    "Other emergency admissions": "adm_other",
}
NUMBERS = list(COLUMNS.values())[4:]


def parse_period(text):
    """'MSitAE-NOVEMBER-2026' -> 2026-11-01."""
    _, month, year = text.strip().split("-")
    return pd.to_datetime(f"1 {month} {year}", format="%d %B %Y").date()


def read_file(path):
    """Return (providers, total). Stops with an error if the file looks wrong."""
    raw = pd.read_csv(path, dtype=str, encoding="utf-8-sig").dropna(how="all")
    raw.columns = raw.columns.str.strip()
    if list(raw.columns) != list(COLUMNS):
        raise ValueError(f"{path}: columns are not the 22 we expect")

    df = raw.rename(columns=COLUMNS)
    # Some older files have a space after the region name, which splits one region into two.
    text = ["period", "org_code", "parent_org", "org_name"]
    df[text] = df[text].apply(lambda column: column.str.strip())
    df[NUMBERS] = df[NUMBERS].apply(pd.to_numeric).astype("int64")

    is_total = df["org_code"].str.upper() == "TOTAL"
    if is_total.sum() != 1:
        raise ValueError(f"{path}: expected one TOTAL row, found {is_total.sum()}")

    periods = df.loc[~is_total, "period"].unique()
    if len(periods) != 1:
        raise ValueError(f"{path}: expected one month, found {len(periods)}")
    df["period"] = parse_period(periods[0])

    return df[~is_total].reset_index(drop=True), df[is_total].reset_index(drop=True)
