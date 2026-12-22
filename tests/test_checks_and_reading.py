import datetime

import pandas as pd
import pytest

import checks
from read_file import COLUMNS, NUMBERS, parse_period, read_file


def make(code, **numbers):
    row = {"period": "MSitAE-NOVEMBER-2026", "org_code": code, "parent_org": "REGION", "org_name": f"Trust {code}"}
    return row | dict.fromkeys(NUMBERS, 0) | numbers


@pytest.fixture
def good():
    df = pd.DataFrame([make("AAA", att_type1=100, over4_type1=40), make("BBB", att_type1=50, over4_type1=10)])
    total = pd.DataFrame([make("TOTAL", att_type1=150, over4_type1=50)])
    return df, total


def write_csv(tmp_path, rows):
    names = {short: heading for heading, short in COLUMNS.items()}
    path = tmp_path / "month.csv"
    pd.DataFrame(rows).rename(columns=names).to_csv(path, index=False)
    return path


def test_good_data_passes_every_check(good):
    assert [check(*good) for check in checks.CHECKS] == [0] * len(checks.CHECKS)


def test_finds_negative_number(good):
    good[0].loc[0, "att_type2"] = -1
    assert checks.negative_numbers(*good) == 1


def test_finds_more_late_patients_than_patients(good):
    good[0].loc[1, "over4_type1"] = 51
    assert checks.over4_above_attendances(*good) == 1


def test_finds_repeated_provider(good):
    good[0].loc[1, "org_code"] = "AAA"
    assert checks.repeated_providers(*good) == 1


def test_finds_missing_name(good):
    good[0].loc[0, "org_name"] = None
    assert checks.missing_names(*good) == 1


def test_finds_total_that_does_not_add_up(good):
    good[1].loc[0, "att_type1"] = 151
    assert checks.columns_not_matching_total(*good) == 1


def test_parse_period():
    assert parse_period("MSitAE-NOVEMBER-2026") == datetime.date(2026, 11, 1)


def test_total_row_is_kept_out_of_providers(tmp_path):
    providers, total = read_file(write_csv(tmp_path, [make("AAA", att_type1=5), make("TOTAL", att_type1=5)]))
    assert list(providers["org_code"]) == ["AAA"]
    assert len(total) == 1


def test_wrong_columns_are_rejected(tmp_path):
    path = write_csv(tmp_path, [make("AAA"), make("TOTAL")])
    pd.read_csv(path).drop(columns="Org Code").to_csv(path, index=False)
    with pytest.raises(ValueError, match="22"):
        read_file(path)


def test_spaces_around_region_names_are_removed(tmp_path):
    row = make("AAA") | {"parent_org": "NHS ENGLAND NORTH WEST "}
    providers, _ = read_file(write_csv(tmp_path, [row, make("TOTAL")]))
    assert providers["parent_org"].iloc[0] == "NHS ENGLAND NORTH WEST"
