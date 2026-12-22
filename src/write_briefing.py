"""Ask a local AI model to write the monthly briefing. It is only saved if every sentence passes the checker.

    python src/write_briefing.py 2026-11
"""
import argparse
import datetime
import json
import sys
import urllib.request

from briefing_facts import get_facts
from db import ROOT, connect
from number_checker import check_briefing

OLLAMA = "http://localhost:11434/api/chat"
SENTENCES = 5
MUST_INCLUDE = "liverpool_within_4h"

RULES = f"""You write short NHS briefings for busy managers, in plain British English.
Choose the {SENTENCES} facts that matter most to a manager in Liverpool. Always include {MUST_INCLUDE}, and put it first.
Include at least one North West or England fact, so the reader can compare.
Write one sentence for each fact you choose. Rules for every sentence:
- Name the place, and only that place.
- Give the earlier figure first and the latest figure second, copied exactly. You may add the change after them.
- Say clearly whether it rose, fell or stayed the same.
- Use the words in "about" to say what was measured, keeping phrases such as "within 4 hours".
- Use digits, never number words. Do not write "nearly", "over" or "about" before a number.
- Never give a reason or an opinion. The data does not say why anything happened.
- Write a natural sentence ending in a full stop. Never copy the data line.

Examples of the style, using a made-up place and made-up numbers:
- In Exampletown, the share of major A&E patients dealt with within 4 hours rose from 61.0% in May 2020 to 63.5% in May 2021, up 2.5 points.
- The number of Exampletown patients who waited 12 hours or more for a bed fell from 310 to 279, down 10.0%.
- Exampletown rose from 9th to 7th place among the 20 North West trusts."""


def as_prompt(facts):
    lines = []
    for f in facts:
        change = "stayed the same" if f.direction == "flat" else f"{f.direction} {f.change}".strip()
        if f.measure == "rank" and f.direction != "flat":
            change = "fell" if f.direction == "down" else "rose"
        place = "the North West" if f.place == "North West" else f.place
        lines.append(f"- {f.id} | place: {place} | about: {f.meaning} | "
                     f"{f.last_year}: {f.before} | {f.this_year}: {f.now} | change: {change}")
    return "Facts:\n" + "\n".join(lines)


def ask_ollama(messages, fact_ids, model):
    """One call to the model on this computer. The schema makes it answer as a list of fact + text."""
    schema = {"type": "object", "required": ["sentences"], "properties": {"sentences": {
        "type": "array", "minItems": SENTENCES, "maxItems": SENTENCES, "items": {
            "type": "object", "required": ["fact", "text"],
            "properties": {"fact": {"type": "string", "enum": fact_ids}, "text": {"type": "string"}}}}}}
    body = {"model": model, "messages": messages, "format": schema, "stream": False, "think": False,
            "keep_alive": "1m", "options": {"temperature": 0.3, "num_ctx": 4096, "num_predict": 700}}
    request = urllib.request.Request(OLLAMA, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=600) as response:
        return json.load(response)["message"]["content"]


def write(facts, ask, tries=3):
    """Ask, check, and send the problems back. Returns (sentences or None, a log of every try)."""
    messages = [{"role": "system", "content": RULES}, {"role": "user", "content": as_prompt(facts)}]
    log = []
    for _ in range(tries):
        answer = ask(messages)
        try:
            sentences = json.loads(answer)["sentences"]
            problems = check_briefing(sentences, facts, SENTENCES, MUST_INCLUDE)
        except (ValueError, KeyError, TypeError):
            sentences, problems = [], {0: ["the answer was not in the right format"]}
        log.append({"sentences": sentences, "problems": problems})
        if not problems:
            return sentences, log
        feedback = "\n".join(f"- {f'Sentence {n}' if n else 'Overall'}: {'; '.join(p)}" for n, p in problems.items())
        messages += [{"role": "assistant", "content": answer},
                     {"role": "user", "content": f"Some sentences broke the rules:\n{feedback}\n"
                                                 f"Fix them and send all {SENTENCES} again."}]
    return None, log


def as_markdown(sentences, facts, model, tries):
    bullets = "\n".join(f"- {s['text']}" for s in sentences[1:])
    return f"""# AI-written briefing: Liverpool A&E, {facts[0].this_year}

**{sentences[0]['text']}**

{bullets}

---

An AI model ({model}), running on a laptop, chose the points and wrote the sentences. Fixed rules then checked every number, date, place and direction against the database. This version passed on try {tries}.

Figures are for major (Type 1) A&E, including booked appointments. "Within 4 hours" means admitted, transferred or discharged within 4 hours of arriving. A 12-hour wait is counted from the decision to admit. Changes are worked out before rounding.

Source: NHS England, [A&E Attendances and Emergency Admissions](https://www.england.nhs.uk/statistics/statistical-work-areas/ae-waiting-times-and-activity/).
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("month", help="for example 2026-11")
    parser.add_argument("--model", default="qwen3:8b")
    args = parser.parse_args()

    with connect() as conn:
        facts = get_facts(conn, datetime.date.fromisoformat(args.month + "-01"))
    try:
        sentences, log = write(facts, lambda messages: ask_ollama(messages, [f.id for f in facts], args.model))
    except OSError as error:  # not running, model missing, or too slow
        sys.exit(f"Could not use the AI model. Is Ollama running, with {args.model} installed? ({error})")

    for number, attempt in enumerate(log, 1):
        print(f"Try {number}: {'blocked' if attempt['problems'] else 'passed'}")
        for position, problems in attempt["problems"].items():
            text = attempt["sentences"][position - 1]["text"] if position else "(whole answer)"
            print(f"  {text}\n    -> {'; '.join(problems)}")
    if sentences is None:
        sys.exit("Nothing saved: the AI did not produce a briefing that passed every check.")

    path = ROOT / "reports" / f"ai_briefing_{args.month.replace('-', '_')}.md"
    path.write_text(as_markdown(sentences, facts, args.model, len(log)), encoding="utf-8")
    print(f"Saved {path.name}")
