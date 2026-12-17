#!/usr/bin/env python3
"""Import the supplied Customer Journey Analytics Developer study materials."""
import json
import pathlib
import re
from collections import Counter

from bs4 import BeautifulSoup

ROOT = pathlib.Path(__file__).resolve().parent.parent
CERT_ID = "ad0-e604"
NAME = "Adobe Customer Journey Analytics Developer Expert"
GUIDE_SOURCE = "CJA_Developer_Expert_Comprehensive_Study_Guide.html"
EXAM_SOURCE = "CJA_Developer_Expert_102_Scenario_Practice_Exam.html"
GUIDE_OUTPUT = "Complete_Study_Guide_AD0-E604.html"
DOMAINS = [
    ("Connections", "connections", 22),
    ("Data Views", "dataviews", 30),
    ("Data Validation and Troubleshooting", "validation", 34),
    ("Reporting and Activation", "reporting", 14),
]


def text(node):
    return node.get_text(" ", strip=True)


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def main():
    source = ROOT / "original-sources"
    guide = BeautifulSoup((source / GUIDE_SOURCE).read_text(encoding="utf8"), "html.parser")
    original_text = guide.get_text(" ", strip=True)
    used_ids = {node["id"] for node in guide.select("[id]")}
    for heading in guide.select("h2, h3, h4"):
        if heading.get("id"):
            continue
        slug = re.sub(r"[^a-z0-9]+", "-", text(heading).lower()).strip("-") or "heading"
        anchor, suffix = slug, 2
        while anchor in used_ids:
            anchor = f"{slug}-{suffix}"
            suffix += 1
        heading["id"] = anchor
        used_ids.add(anchor)
    for link in guide.select('a[href^="#"]'):
        if link["href"][1:] not in used_ids:
            raise ValueError(f"Unresolved guide link: {link['href']}")
    theme = guide.new_tag("link", rel="stylesheet", href="assets/css/guide-theme.css?v=20261216-navigation")
    guide.head.append(theme)
    guide.head.append(guide.new_tag("script", src="assets/js/guide-navigation.js", defer=True))
    if guide.get_text(" ", strip=True) != original_text:
        raise ValueError("Guide text changed during import")

    domains = []
    chapters = []
    for index, (name, section_id, weight) in enumerate(DOMAINS, 1):
        section = guide.find("section", id=section_id)
        if section is None or section.find("h2") is None:
            raise ValueError(f"Missing guide section: {section_id}")
        topics = [text(heading) for heading in section.select("h3")]
        domains.append({"id": f"domain-{index}", "name": name, "weight": weight, "keyTopics": topics})
        chapters.append({
            "id": section_id, "title": name, "domain": name, "weight": weight,
            "overview": "", "topics": topics, "content": "",
        })

    exam_soup = BeautifulSoup((source / EXAM_SOURCE).read_text(encoding="utf8"), "html.parser")
    questions = []
    seen = set()
    domain_lookup = {name: (f"domain-{index}", section_id)
                     for index, (name, section_id, _) in enumerate(DOMAINS, 1)}
    numbers = set()
    for item in exam_soup.select("section.question"):
        match = re.fullmatch(r"question-(\d+)", item.get("id", ""))
        if not match:
            raise ValueError(f"Unexpected question ID: {item.get('id')}")
        index = int(match.group(1))
        if index in numbers:
            raise ValueError(f"Duplicate question number: {index}")
        numbers.add(index)
        domain_name = item.get("data-domain")
        if domain_name not in domain_lookup:
            raise ValueError(f"Unknown domain for question {index}: {domain_name}")
        heading = item.find("h3")
        stem = re.sub(rf"^{index}\.\s*", "", text(heading), count=1)
        options = []
        for option_index, label in enumerate(item.select("label.option")):
            letter = chr(ord("A") + option_index)
            input_node, span = label.find("input"), label.find("span")
            if not input_node or input_node.get("value") != str(option_index) or not span or not span.b:
                raise ValueError(f"Unexpected option on question {index}")
            if text(span.b) != f"{letter}.":
                raise ValueError(f"Unexpected option label on question {index}")
            option_text = text(span)[len(letter) + 1:].strip()
            options.append({"id": f"opt-{letter.lower()}", "text": option_text})
        answer = int(item["data-answer"])
        explanation = item.get("data-explanation", "").strip()
        if not stem or len(options) < 2 or not all(option["text"] for option in options):
            raise ValueError(f"Incomplete question {index}")
        if not 0 <= answer < len(options) or not explanation:
            raise ValueError(f"Invalid answer or explanation on question {index}")
        identity = (stem, tuple(option["text"] for option in options))
        if identity in seen:
            raise ValueError(f"Duplicate question {index}")
        seen.add(identity)
        domain_id, section_id = domain_lookup[domain_name]
        questions.append({
            "id": f"ad0-e604-practice-{index:03d}", "chapterId": section_id,
            "domainId": domain_id, "topic": domain_name, "difficulty": "expert",
            "type": "single", "question": stem, "options": options,
            "correctAnswers": [options[answer]["id"]], "explanation": explanation,
            "incorrectExplanations": {}, "explanationSource": EXAM_SOURCE,
        })
    if numbers != set(range(1, 103)):
        raise ValueError("Expected question numbers 1 through 102")

    cert_path = ROOT / "data" / "certifications.json"
    certifications = json.loads(cert_path.read_text(encoding="utf8"))
    cert_entry = {
        "id": CERT_ID, "name": NAME, "code": "AD0-E604",
        "description": "Developer study track covering Customer Journey Analytics connections, data views, validation, troubleshooting, reporting and activation.",
        "contentAvailable": True, "examFile": f"data/{CERT_ID}/exam.json",
        "chaptersFile": f"data/{CERT_ID}/chapters.json",
        "questionsFile": f"data/{CERT_ID}/questions.json",
        "icon": "📘", "questionCount": len(questions),
        "officialLinks": {
            "examDetails": "https://certification.adobe.com/certification/customer-journey-analytics-developer-expert/197?tab=certificate1",
            "examPrepGuide": "https://certification.adobe.com/courses/1182",
            "certificationPortal": "https://certification.adobe.com/courses/197",
            "practiceTest": "https://certification.adobe.com/courses/1009",
        },
    }
    existing = next((cert for cert in certifications if cert["id"] == CERT_ID), None)
    if existing is None:
        certifications.append(cert_entry)
    else:
        existing.update(cert_entry)

    data_dir = ROOT / "data" / CERT_ID
    data_dir.mkdir(parents=True, exist_ok=True)
    (ROOT / GUIDE_OUTPUT).write_text(str(guide), encoding="utf8")
    write_json(data_dir / "exam.json", {
        "certificationId": CERT_ID, "code": "AD0-E604", "name": NAME,
        "specifications": {}, "domains": domains,
    })
    write_json(data_dir / "chapters.json", {"certificationId": CERT_ID, "chapters": chapters})
    write_json(data_dir / "questions.json", {"certificationId": CERT_ID, "questions": questions})
    write_json(cert_path, certifications)
    print(f"AD0-E604: {len(questions)} questions; domains: {dict(Counter(q['topic'] for q in questions))}")


if __name__ == "__main__":
    main()
