#!/usr/bin/env python3
"""Apply maintained study-guide rationales to existing practice banks."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_explanations():
    return json.loads((ROOT / "data/practice-explanations.json").read_text(encoding="utf8"))


def apply_explanation(question, explanations):
    question["explanation"] = explanations[question["id"]]
    question["explanationSource"] = "Portal-authored rationale based on study material; answer key retained from source."


def main():
    explanations = load_explanations()
    seen = set()
    banks = []
    for cert_id in ("ad0-e408", "ad0-e606", "ad0-e613"):
        path = ROOT / "data" / cert_id / "questions.json"
        data = json.loads(path.read_text(encoding="utf8"))
        for question in data["questions"]:
            if question["id"] in explanations:
                apply_explanation(question, explanations)
                seen.add(question["id"])
        banks.append((path, data))
    missing = set(explanations) - seen
    if missing:
        raise ValueError(f"Explanations have no matching questions: {sorted(missing)}")
    for path, data in banks:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(f"Applied {len(seen)} study-guide rationales")


if __name__ == "__main__":
    main()
