"""Work out the facts the AI is allowed to write about. Every number comes from SQL."""
from dataclasses import dataclass

LIVERPOOL = "REM"
NORTH_WEST = "NHS ENGLAND NORTH WEST"


@dataclass
class Fact:
    id: str
    place: str        # the place the sentence must be about
    measure: str      # within_4h, over_4h, wait_12h, attendances or rank
    meaning: str      # plain description given to the AI
    before: str       # the figure a year ago, exactly as it must be written
    now: str          # the figure this month
    change: str       # the size of the change, or "" when there is none
    direction: str    # up, down or flat
    last_year: str    # "November 2025"
    this_year: str    # "November 2026"
    extra: str = ""   # for the ranking: how many trusts there are


def direction_of(change):
    return "flat" if abs(change) < 0.05 else "up" if change > 0 else "down"


def ordinal(n):
    ending = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{ending}"


PLACE_FIGURES = """
    SELECT SUM(att_type1), SUM(over4_type1), SUM(dta_12h_plus)
    FROM v_monthly_kpi
    WHERE period = %(period)s
      AND (%(org)s::text IS NULL OR org_code = %(org)s)
      AND (%(region)s::text IS NULL OR parent_org = %(region)s)"""


def get_facts(conn, period):
    """Compare one month with the same month a year earlier."""
    year_ago = period.replace(year=period.year - 1)
    labels = {"last_year": f"{year_ago:%B %Y}", "this_year": f"{period:%B %Y}"}
    facts = []

    def add_count(fact_id, place, measure, meaning, before, now):
        change = 100 * (now - before) / before
        facts.append(Fact(fact_id, place, measure, meaning, f"{before:,}", f"{now:,}",
                          "" if direction_of(change) == "flat" else f"{abs(change):.1f}%", direction_of(change), **labels))

    for name, place, org, region in [("liverpool", "Liverpool", LIVERPOOL, None),
                                     ("north_west", "North West", None, NORTH_WEST),
                                     ("england", "England", None, None)]:
        old, new = ([int(v or 0) for v in conn.execute(PLACE_FIGURES, {"period": p, "org": org, "region": region}).fetchone()]
                    for p in (year_ago, period))
        if not old[0] or not new[0]:
            raise ValueError(f"No data for {place} in {labels['last_year']} or {labels['this_year']}")

        before, now = (100 * (attended - over4) / attended for attended, over4, _ in (old, new))
        change = now - before
        facts.append(Fact(f"{name}_within_4h", place, "within_4h",
                          "share of major A&E patients dealt with within 4 hours",
                          f"{before:.1f}%", f"{now:.1f}%",
                          "" if direction_of(change) == "flat" else f"{abs(change):.1f} points",
                          direction_of(change), **labels))
        add_count(f"{name}_wait_12h", place, "wait_12h", "patients who waited 12 hours or more for a bed", old[2], new[2])
        if name == "liverpool":
            add_count("liverpool_over_4h", place, "over_4h", "patients who waited more than 4 hours", old[1], new[1])
            add_count("liverpool_attendances", place, "attendances", "attendances at major A&E", old[0], new[0])

    ranks = dict(conn.execute("SELECT period, nw_rank FROM v_north_west_rank WHERE org_code = %s AND period IN (%s, %s)",
                              (LIVERPOOL, year_ago, period)).fetchall())
    trusts = conn.execute("SELECT MAX(nw_providers) FROM v_north_west_rank WHERE period = %s", (period,)).fetchone()[0]
    # Moving from 11th to 18th is a fall, so a bigger number means "down".
    facts.append(Fact("liverpool_rank", "Liverpool", "rank", f"place among the {trusts} North West trusts",
                      ordinal(ranks[year_ago]), ordinal(ranks[period]), "",
                      direction_of(ranks[year_ago] - ranks[period]), extra=str(trusts), **labels))
    return facts
