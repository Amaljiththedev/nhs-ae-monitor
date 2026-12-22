"""Check sentences written by the AI against the facts. No AI is used here, only fixed rules."""
import re

NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?(?:st|nd|rd|th)?(?:%| points?)?")
HOURS = re.compile(r"\b(?:4|12)(?:\+| or more)?[- ]hours?\b", re.I)

UP = {"rose", "rise", "risen", "rising", "up", "increase", "increased", "grew", "grown", "climbed", "higher", "jumped", "gained"}
DOWN = {"fell", "fall", "fallen", "falling", "down", "decrease", "decreased", "dropped", "drop", "declined", "decline",
        "slipped", "lower", "reduced"}
FLAT = {"unchanged", "same", "steady", "stayed", "remained", "flat"}
BETTER = {"better", "improved", "improvement", "improving"}
WORSE = {"worse", "worsened", "worsening", "deteriorated"}
HIGHER_IS_BETTER = {"within_4h", "rank"}

NUMBER_WORDS = {"one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "half",
                "third", "quarter", "fifth", "double", "doubled", "twice", "triple", "tripled", "dozen", "hundred",
                "thousand", "million", "most", "majority"}
CAUSES = re.compile(r"\b(because|due to|caused?|driven by|led to|as a result|thanks to|owing to|reflect\w*)\b", re.I)
VAGUE = re.compile(r"\b(about|around|nearly|almost|roughly|approximately|over|under|above|below|more than|less than|at least)\s+\d", re.I)
NEGATIVE = re.compile(r"\b(not|never|failed)\b|n't\b", re.I)

# For each measure: what the sentence must say, and what would mean it is about something else.
WORDING = {
    "within_4h": (r"(within|inside) 4 hours", r"(more|longer) than 4 hours|over 4 hours|12|attendances"),
    "over_4h": (r"((more|longer) than|over) 4 hours", r"(within|inside) 4 hours|\b12\b|attendances"),
    "wait_12h": (r"\b12(\+| or more)?[- ]hours?", r"4 hours|attendances"),
    "attendances": (r"attendances", r"hours|wait"),
    "rank": (r"rank|place|position", r"hours|wait|attendances"),
}
PLACES = {"Liverpool", "North West", "England"}
CAPITALS_ALLOWED = {"Liverpool", "University", "Hospitals", "North", "West", "England", "NHS", "A", "E", "Trust"}


def check_sentence(text, fact):
    """Return a list of problems. An empty list means the sentence is safe to use."""
    problems = []
    if ":" in text or "|" in text or not text.strip().endswith("."):
        problems.append("write a full sentence ending in a full stop, not a copy of the data line")
    words = set(re.findall(r"[a-z]+", text.lower()))
    labels = (fact.last_year, fact.this_year)

    # 1. Numbers: only the right ones, written exactly, earlier figure first.
    plain = HOURS.sub("", text)
    for label in labels:
        plain = plain.replace(label, " ")
    found = [n.rstrip(",") for n in NUMBER.findall(plain.replace("percentage points", "points"))]
    allowed = [[fact.before, fact.now]]
    allowed += [allowed[0] + [extra] for extra in (fact.change, fact.extra) if extra]
    if fact.extra:  # "Among the 18 trusts, Liverpool fell from 11th to 18th" is fine too
        allowed.append([fact.extra] + allowed[0])
    if found not in allowed:
        problems.append(f"numbers must be {' then '.join(allowed[1] if len(allowed) > 1 else allowed[0])}, but the sentence has {' then '.join(found) or 'none'}")
    if words & NUMBER_WORDS:
        problems.append(f"numbers written as words: {', '.join(sorted(words & NUMBER_WORDS))}")
    if VAGUE.search(plain):
        problems.append("vague word before a number, such as 'nearly' or 'over'")

    # 2. Dates: each month must sit with its own figure.
    first, second = text.find(fact.before), text.rfind(fact.now)
    old_label, new_label = (text.find(label) for label in labels)
    # This year's date may only come before this year's figure if last year's date was given first.
    new_too_early = first < new_label < second and not 0 <= old_label < new_label
    if old_label > second or new_too_early:
        problems.append("a date is next to the wrong number")

    # 3. Direction.
    better, worse = ("up", "down") if fact.measure in HIGHER_IS_BETTER else ("down", "up")
    said = {way for way, vocabulary in (("up", UP), ("down", DOWN), ("flat", FLAT), (better, BETTER), (worse, WORSE))
            if words & vocabulary}
    if said != {fact.direction}:
        problems.append(f"direction must be '{fact.direction}', but the sentence says {', '.join(sorted(said)) or 'nothing'}")
    if re.search(r", (up|down)\.$", text.strip()):
        problems.append("ends with 'up' or 'down' but no amount")
    if NEGATIVE.search(text):
        problems.append("negative wording, such as 'not', can reverse the meaning")

    # 4. The right place and the right measure.
    others = PLACES - {fact.place} - ({"North West"} if fact.measure == "rank" else set())
    if fact.place not in text or any(place in text for place in others):
        problems.append(f"must be about {fact.place} only")
    must, must_not = WORDING[fact.measure]
    if not re.search(must, text, re.I) or re.search(must_not, text, re.I):
        problems.append(f"must describe: {fact.meaning}")
    months = {word for label in labels for word in label.split()}
    strangers = set(re.findall(r"(?<=[a-z,;%\d] )[A-Z][A-Za-z]*", text)) - CAPITALS_ALLOWED - months
    if strangers:
        problems.append(f"names that are not in the facts: {', '.join(sorted(strangers))}")

    # 5. No reasons: the data shows what happened, not why.
    if CAUSES.search(text):
        problems.append("gives a reason, but the data does not say why")
    return problems


def check_briefing(sentences, facts, how_many, must_include):
    """Check the whole answer. Returns {position: problems}; position 0 is about the set as a whole."""
    by_id = {fact.id: fact for fact in facts}
    chosen = [s["fact"] for s in sentences]
    overall = []
    if len(chosen) != how_many or len(set(chosen)) != len(chosen):
        overall.append(f"write exactly {how_many} sentences, each about a different fact")
    if must_include not in chosen:
        overall.append(f"must include {must_include}")
    if not any(fact_id in by_id and by_id[fact_id].place != by_id[must_include].place for fact_id in chosen):
        overall.append("include at least one North West or England fact, so the reader can compare")
    result = {0: overall} if overall else {}
    for position, sentence in enumerate(sentences, 1):
        fact = by_id.get(sentence["fact"])
        problems = check_sentence(sentence["text"], fact) if fact else ["unknown fact"]
        if problems:
            result[position] = problems
    return result
