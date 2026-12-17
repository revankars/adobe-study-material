#!/usr/bin/env python3
"""Import the supplied AD2-E905 study guide and practice test."""
import json
import pathlib
import re

from bs4 import BeautifulSoup

ROOT = pathlib.Path(__file__).resolve().parent.parent
CERT_ID = "ad2-e905"
NAME = "Adobe CX Coworker Qualified Credential"
GUIDE_SOURCE = "AD2-E905_Study_Material.html"
TEST_SOURCE = "AD2-E905_Practice_Test.html"
GUIDE_OUTPUT = "Complete_Study_Guide_AD2-E905.html"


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
        slug = re.sub(r"[^a-z0-9]+", "-", heading.get_text(" ", strip=True).lower()).strip("-") or "heading"
        anchor, suffix = slug, 2
        while anchor in used_ids:
            anchor = f"{slug}-{suffix}"
            suffix += 1
        heading["id"] = anchor
        used_ids.add(anchor)
    guide.main["class"] = guide.main.get("class", []) + ["cx-guide"]
    guide.head.append(guide.new_tag("link", rel="stylesheet", href="assets/css/guide-theme.css?v=20261216-navigation"))
    guide.head.append(guide.new_tag("script", src="assets/js/guide-navigation.js", defer=True))
    if guide.get_text(" ", strip=True) != original_text:
        raise ValueError("Guide text changed during import")

    domains, chapters = [], []
    for number in range(1, 6):
        section = guide.find("section", id=f"domain{number}")
        if section is None or section.h2 is None:
            raise ValueError(f"Missing domain {number}")
        title = re.sub(r"^\d+\.\s*", "", section.h2.get_text(" ", strip=True))
        topics = [heading.get_text(" ", strip=True) for heading in section.select("h3")]
        domains.append({"id": f"domain-{number}", "name": title, "keyTopics": topics})
        chapters.append({"id": section["id"], "title": title, "domain": title,
                         "overview": "", "topics": topics, "content": ""})

    test = (source / TEST_SOURCE).read_text(encoding="utf8")
    match = re.search(r"\bconst\s+questions\s*=\s*", test)
    if not match:
        raise ValueError("Missing practice questions")
    rows, _ = json.JSONDecoder().raw_decode(test[match.end():])
    if len(rows) != 30 or [row["n"] for row in rows] != list(range(1, 31)):
        raise ValueError("Expected 30 consecutive questions")
    questions = []
    for row in rows:
        number, domain, answer = row["n"], row["d"], row["a"]
        if domain not in range(1, 6) or not isinstance(answer, int) or not 0 <= answer < len(row["o"]):
            raise ValueError(f"Invalid domain or answer for question {number}")
        if not row["q"] or not row["e"] or len(row["o"]) < 2 or not all(row["o"]):
            raise ValueError(f"Incomplete question {number}")
        options = [{"id": f"opt-{chr(97 + index)}", "text": value}
                   for index, value in enumerate(row["o"])]
        questions.append({
            "id": f"{CERT_ID}-practice-{number:03d}", "chapterId": f"domain{domain}",
            "domainId": f"domain-{domain}", "topic": domains[domain - 1]["name"],
            "difficulty": "qualified", "type": "single", "question": row["q"],
            "options": options, "correctAnswers": [options[answer]["id"]],
            "explanation": row["e"], "incorrectExplanations": {}, "explanationSource": TEST_SOURCE,
        })

    cert_path = ROOT / "data" / "certifications.json"
    certifications = json.loads(cert_path.read_text(encoding="utf8"))
    entry = {
        "id": CERT_ID, "name": NAME, "code": "AD2-E905",
        "description": "Study agentic architecture, insight-to-action workflows, AEM, external AI platforms and Brand Concierge.",
        "contentAvailable": True, "examFile": f"data/{CERT_ID}/exam.json",
        "chaptersFile": f"data/{CERT_ID}/chapters.json",
        "questionsFile": f"data/{CERT_ID}/questions.json",
        "icon": "✦", "questionCount": len(questions),
        "officialLinks": {
            "certificationPortal": "https://certification.adobe.com/",
        },
    }
    existing = next((cert for cert in certifications if cert["id"] == CERT_ID), None)
    if existing is None:
        certifications.append(entry)
    else:
        existing.update(entry)

    data_dir = ROOT / "data" / CERT_ID
    data_dir.mkdir(parents=True, exist_ok=True)
    (ROOT / GUIDE_OUTPUT).write_text(str(guide), encoding="utf8")
    write_json(data_dir / "exam.json", {
        "certificationId": CERT_ID, "code": "AD2-E905", "name": NAME,
        "specifications": {}, "domains": domains,
    })
    write_json(data_dir / "chapters.json", {"certificationId": CERT_ID, "chapters": chapters})
    write_json(data_dir / "questions.json", {"certificationId": CERT_ID, "questions": questions})
    write_json(cert_path, certifications)
    print(f"AD2-E905: {len(questions)} questions across {len(domains)} domains")


if __name__ == "__main__":
    main()
