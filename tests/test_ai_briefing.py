"""Tests for the AI briefing. They use a stand-in for the AI, so they run anywhere, including on GitHub."""
import datetime
import json

import pytest

from briefing_facts import Fact, get_facts
from db import connect
from number_checker import check_briefing, check_sentence
from write_briefing import write

DATES = {"last_year": "November 2025", "this_year": "November 2026"}
WITHIN = Fact("liverpool_within_4h", "Liverpool", "within_4h", "share dealt with within 4 hours",
              "52.1%", "48.2%", "3.9 points", "down", **DATES)
LONG = Fact("liverpool_wait_12h", "Liverpool", "wait_12h", "waited 12 hours or more", "1,040", "1,270", "22.1%", "up", **DATES)
FLAT = Fact("north_west_within_4h", "North West", "within_4h", "share dealt with within 4 hours",
            "57.8%", "57.8%", "", "flat", **DATES)
RANK = Fact("liverpool_rank", "Liverpool", "rank", "place", "11th", "18th", "", "down", extra="18", **DATES)


@pytest.mark.parametrize("fact, text", [
    (WITHIN, "In Liverpool, the share of patients dealt with within 4 hours fell from 52.1% to 48.2%, down 3.9 points."),
    (WITHIN, "Liverpool dealt with 52.1% of patients within 4 hours in November 2025, and this fell to 48.2% in November 2026."),
    (WITHIN, "In November 2025 Liverpool dealt with 52.1% within 4 hours, and in November 2026 this fell to 48.2%."),
    (LONG, "Liverpool patients who waited 12 hours or more for a bed rose from 1,040 to 1,270, up 22.1%."),
    (FLAT, "The North West stayed the same within 4 hours, at 57.8% in November 2025 and 57.8% in November 2026."),
    (RANK, "Liverpool fell from 11th to 18th place out of 18 North West trusts."),
    (RANK, "Among the 18 North West trusts, Liverpool fell from 11th to 18th place."),
])
def test_true_sentences_pass(fact, text):
    assert check_sentence(text, fact) == []


@pytest.mark.parametrize("fact, text", [
    (WITHIN, "Liverpool within 4 hours fell from 52.1% to 47.2%."),                             # wrong number
    (WITHIN, "Liverpool within 4 hours fell from 52.1% to 48.2%, down 3.9%."),                  # points are not per cent
    (WITHIN, "Liverpool within 4 hours fell from 48.2% to 52.1%."),                             # swapped
    (WITHIN, "Liverpool within 4 hours rose from 52.1% to 48.2%."),                             # wrong direction
    (WITHIN, "Liverpool within 4 hours improved from 52.1% to 48.2%."),                         # a fall called better
    (WITHIN, "England within 4 hours fell from 52.1% to 48.2%."),                               # wrong place
    (WITHIN, "Liverpool patients who waited more than 4 hours fell from 52.1% to 48.2%."),      # wrong measure
    (WITHIN, "Liverpool within 4 hours fell from 52.1% in November 2026 to 48.2%."),            # wrong date
    (WITHIN, "Liverpool within 4 hours fell from 52.1% to 48.2% in November 2025."),            # wrong date
    (WITHIN, "Liverpool within 4 hours fell from 52.1% to 48.2% because of staff shortages."),  # invented reason
    (WITHIN, "Liverpool within 4 hours fell from 52.1% to 48.2%, behind Manchester."),          # invented name
    (WITHIN, "Liverpool within 4 hours fell from 52.1% to 48.2%, so half waited longer."),      # number as a word
    (WITHIN, "Liverpool within 4 hours did not fall from 52.1% to 48.2%."),                     # reversed by "not"
    (WITHIN, "Liverpool within 4 hours fell from nearly 52.1% to 48.2%."),                      # vague
    (WITHIN, "Fewer Liverpool patients were dealt with within 4 hours."),                       # no numbers
    (WITHIN, "Liverpool: within 4 hours, November 2025: 52.1%, November 2026: 48.2%, change: down 3.9 points"),  # copied data
    (LONG, "Liverpool 12 hour waits for a bed improved from 1,040 to 1,270."),                  # a rise in waits called better
    (FLAT, "The North West within 4 hours rose from 57.8% to 57.8%."),                          # a change that did not happen
])
def test_false_sentences_are_blocked(fact, text):
    assert check_sentence(text, fact) != []


@pytest.fixture(scope="module")
def facts():
    with connect() as conn:
        return get_facts(conn, datetime.date(2026, 11, 1))


def test_facts_match_the_checked_briefing(facts):
    figures = {f.id: (f.before, f.now, f.change, f.direction) for f in facts}
    assert figures["liverpool_within_4h"] == ("52.1%", "48.2%", "3.9 points", "down")
    assert figures["liverpool_wait_12h"] == ("1,040", "1,270", "22.1%", "up")
    assert figures["liverpool_over_4h"] == ("8,118", "9,000", "10.9%", "up")
    assert figures["liverpool_attendances"] == ("16,940", "17,368", "2.5%", "up")
    assert figures["england_within_4h"] == ("60.3%", "59.1%", "1.3 points", "down")
    assert figures["liverpool_rank"] == ("11th", "18th", "", "down")


def true_sentences(facts):
    """Five true sentences, built from the facts themselves."""
    verbs = {"up": "rose", "down": "fell"}
    phrases = {"within_4h": "share seen within 4 hours", "over_4h": "waits of more than 4 hours",
               "wait_12h": "12 hour waits", "attendances": "attendances"}
    return [{"fact": f.id, "text": f"The {f.place} {phrases[f.measure]} {verbs[f.direction]} from {f.before} to {f.now}."}
            for f in facts if f.measure in phrases and f.direction != "flat"][:5]


def test_a_briefing_with_no_comparison_is_blocked(facts):
    only_liverpool = [s for s in true_sentences(facts) if s["fact"].startswith("liverpool")]
    problems = check_briefing(only_liverpool, facts, len(only_liverpool), "liverpool_within_4h")
    assert list(problems) == [0] and "compare" in problems[0][0]


def test_a_blocked_answer_is_sent_back_and_can_be_fixed(facts):
    good = true_sentences(facts)
    bad = [good[0] | {"text": good[0]["text"].replace("48.2%", "58.2%")}] + good[1:]
    answers, seen = [json.dumps({"sentences": s}) for s in (bad, good)], []

    def stand_in(messages):
        seen.append(messages[-1]["content"])
        return answers.pop(0)

    sentences, log = write(facts, stand_in)
    assert sentences == good and len(log) == 2
    assert "Sentence 1" in seen[1] and "58.2%" in seen[1]


def test_nothing_is_returned_when_the_ai_never_gets_it_right(facts):
    sentences, log = write(facts, lambda messages: "not json")
    assert sentences is None and len(log) == 3
