"""Data checks. Each one returns how many rows have a problem (0 = pass)."""
from read_file import NUMBERS

# Every "over 4 hours" column and the attendances column it belongs to.
PAIRS = {
    "over4_type1": "att_type1",
    "over4_type2": "att_type2",
    "over4_other": "att_other",
    "over4_booked_type1": "booked_type1",
    "over4_booked_type2": "booked_type2",
    "over4_booked_other": "booked_other",
}


def negative_numbers(df, total):
    return int((df[NUMBERS] < 0).any(axis=1).sum())


def over4_above_attendances(df, total):
    wrong = [df[late] > df[everyone] for late, everyone in PAIRS.items()]
    return int(sum(wrong).gt(0).sum())


def repeated_providers(df, total):
    return int(df["org_code"].duplicated().sum())


def missing_names(df, total):
    text = df[["org_code", "parent_org", "org_name"]]
    return int((text.isna() | (text == "")).any(axis=1).sum())


def columns_not_matching_total(df, total):
    """Add up all providers and compare with the NHS TOTAL row, column by column."""
    return int((df[NUMBERS].sum() != total[NUMBERS].iloc[0]).sum())


CHECKS = [
    negative_numbers,
    over4_above_attendances,
    repeated_providers,
    missing_names,
    columns_not_matching_total,
]
