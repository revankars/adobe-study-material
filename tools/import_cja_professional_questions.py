#!/usr/bin/env python3
"""Import the supplied AD0-E610 practice-question study guide."""
import json
import sys
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "original-sources/ad0-e610/CJA_Practice_Questions_Study_Guide.html"
BANK = ROOT / "data/ad0-e610/questions.json"
CHAPTERS = ROOT / "data/ad0-e610/chapters.json"
TOPIC_DOMAINS = {
    "Data ingestion": 1, "Connections": 1, "Stitching": 1, "Data collection": 1,
    "Lookups": 1, "Data views": 2, "Derived fields": 2,
    "Bots": 3, "Validation": 3, "Performance": 3,
    "API": 4, "Exports": 4, "Metrics": 4, "Filters": 4, "Workspace": 4,
    "Datasets": 5, "Governance": 5, "Schemas": 5,
}


def text(node):
    return node.get_text(" ", strip=True)


def main():
    source_path = Path(sys.argv[1]) if len(sys.argv) > 1 else SOURCE
    soup = BeautifulSoup(source_path.read_text(encoding="utf8"), "html.parser")
    cards = soup.select("article.card")
    if len(cards) != 50:
        raise ValueError(f"Expected 50 question cards, found {len(cards)}")
    chapters = json.loads(CHAPTERS.read_text(encoding="utf8"))["chapters"]
    bank = json.loads(BANK.read_text(encoding="utf8"))
    questions = [q for q in bank["questions"] if not q["id"].startswith("ad0-e610-supplied-")]
    imported = []
    for number, card in enumerate(cards, 1):
        if card.get("id") != f"q{number}":
            raise ValueError(f"Unexpected question identifier at {number}: {card.get('id')}")
        for node in card.select(".status, .mine"):
            node.decompose()
        topic = text(card.select_one(".topic"))
        domain = TOPIC_DOMAINS[topic]
        stem = card.select_one(".qtext")
        for pill in stem.select(".pill"):
            pill.decompose()
        options = []
        answers = []
        for option in card.select(".opt"):
            letter = text(option.select_one(".ltr")).lower()
            if letter != chr(ord("a") + len(options)):
                raise ValueError(f"Unexpected option on question {number}")
            option_id = f"opt-{letter}"
            options.append({"id": option_id, "text": text(option.select_one(".otext"))})
            if "correct" in option.get("class", []):
                answers.append(option_id)
        if not text(stem) or len(options) < 2 or not answers:
            raise ValueError(f"Incomplete question {number}")
        answer = card.select_one(".ans")
        explanation_parts = []
        for node in answer.find_all(["p", "li"]):
            if "correct-line" in node.get("class", []) or "note" in node.get("class", []):
                continue
            explanation_parts.append(text(node))
        if not explanation_parts:
            raise ValueError(f"Missing explanation on question {number}")
        note = card.select_one(".note")
        verification = text(note).removeprefix("Note: ") if note else None
        if number == 1:
            verification = "The source notes that this feature name was hard to find in Adobe documentation; the supplied answer key marks Algorithmic Pruning."
        elif number == 35:
            verification = "The supplied answer key uses the Date-Time format setting on a duplicated component."
        elif number == 38:
            verification = "The source says the PDF answer key was hidden; the displayed answer was inferred from an underlined choice."
        if note:
            note.clear()
            note.string = f"Note: {verification}"
        question = {
            "id": f"ad0-e610-supplied-{number:03d}",
            "chapterId": chapters[domain - 1]["id"],
            "domainId": f"domain-{domain}",
            "topic": topic,
            "difficulty": "professional",
            "type": "multi" if len(answers) > 1 else "single",
            "question": text(stem),
            "options": options,
            "correctAnswers": answers,
            "explanation": " ".join(explanation_parts),
            "incorrectExplanations": {},
            "explanationSource": SOURCE.name,
        }
        if verification:
            question["verification"] = verification
        imported.append(question)
    if len({q["id"] for q in questions + imported}) != len(questions) + len(imported):
        raise ValueError("Duplicate question IDs")
    if source_path != SOURCE:
        clean = BeautifulSoup("<!doctype html><html lang='en'><head><meta charset='utf-8'><title>AD0-E610 supplied practice questions</title></head><body></body></html>", "html.parser")
        for card in cards:
            clean.body.append(card)
        SOURCE.write_text(str(clean) + "\n", encoding="utf8")
    bank["questions"] = questions + imported
    BANK.write_text(json.dumps(bank, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(f"Imported {len(imported)} supplied questions; {len(bank['questions'])} total")


if __name__ == "__main__":
    main()
