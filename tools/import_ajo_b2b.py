#!/usr/bin/env python3
"""Import the supplied Journey Optimizer B2B Edition study materials."""
import json
import pathlib
import re
from bs4 import BeautifulSoup
from apply_practice_explanations import apply_explanation, load_explanations

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCE = ROOT / "original-sources"
GUIDE_SOURCE = "AJO-B2B-Business-Practitioner-Study-Guide.html"
EXAM_SOURCE = "AJO-B2B-Practice-Exam.html"
PDF_EXAM_SOURCE = "AJO-B2B-Practice-Test-from-PDF.html"
EXPLAINED_EXAM_SOURCE = "AD4-E613_AJO_B2B_Practice_Exam.html"
GUIDE_OUTPUT = "Complete_Study_Guide_AD0-E613.html"
CERT_ID = "ad0-e613"
CERT_NAME = "Adobe Journey Optimizer B2B Edition Business Practitioner Professional"
CERT_URL = "https://certification.adobe.com/certification/brb-business-practitioner-professional/1373"
LETTERS = "abcdefghijklmnopqrstuvwxyz"


def extract_array(script, name, template_strings=False):
    marker = f"const {name}="
    start = script.index(marker) + len(marker)
    if script[start] != "[":
        raise ValueError(f"{name} is not an array")

    depth, quote, escaped = 0, None, False
    for end in range(start, len(script)):
        char = script[end]
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
        elif char in "\"'`":
            quote = char
        elif char in "[{":
            depth += 1
        elif char in "]}":
            depth -= 1
            if depth == 0:
                array = script[start:end + 1]
                if template_strings:
                    def convert_template(match):
                        value = match.group(1)
                        if "${" in value or re.search(r"\\(?!n)", value):
                            raise ValueError(f"Unsupported template string in {name}")
                        value = json.loads('"' + value.replace('"', '\\"') + '"')
                        return json.dumps(value, ensure_ascii=False)
                    array = re.sub(r"`((?:\\.|[^`])*)`", convert_template, array)
                return json.loads(array)
    raise ValueError(f"Unclosed array for {name}")


def normalize(text):
    return re.sub(r"\s+", " ", text).strip()


def question_key(text):
    return re.sub(r"\W+", "", normalize(text)).casefold()


def read_domains(soup):
    domains = []
    for heading in soup.select("main h2[id^='section-']"):
        match = re.match(r"Section \d+:\s*(.*?)\s*\((\d+)%\)", normalize(heading.get_text(" ", strip=True)))
        if not match:
            raise ValueError(f"Unexpected exam section heading: {heading}")
        topics = []
        overview = ""
        node = heading.find_next_sibling()
        while node is not None and node.name != "h2":
            if node.name == "h3":
                topics.append({"id": node.get("id"), "title": normalize(node.get_text(" ", strip=True))})
            elif node.name == "p" and not overview:
                overview = normalize(node.get_text(" ", strip=True))
            node = node.find_next_sibling()
        domains.append({
            "id": f"domain-{len(domains) + 1}",
            "chapterId": heading["id"],
            "name": match.group(1),
            "weight": int(match.group(2)),
            "overview": overview,
            "topics": topics,
        })
    if not domains:
        raise ValueError("No exam sections found in the guide")
    return domains


def main():
    guide_source = SOURCE / GUIDE_SOURCE
    exam_source = SOURCE / EXAM_SOURCE
    pdf_exam_source = SOURCE / PDF_EXAM_SOURCE
    explained_exam_source = SOURCE / EXPLAINED_EXAM_SOURCE
    if not all(path.is_file() for path in (guide_source, exam_source, pdf_exam_source, explained_exam_source)):
        raise FileNotFoundError("Copy the supplied study guide and practice tests into original-sources/ first")
    certifications_path = ROOT / "data" / "certifications.json"
    certifications = json.loads(certifications_path.read_text(encoding="utf8"))

    guide_html = guide_source.read_text(encoding="utf8")
    list_style = "li{margin:.3em 0}"
    if list_style not in guide_html:
        raise ValueError("Could not apply responsive wrapping to study guide list items")
    guide_html = guide_html.replace(list_style, f"{list_style[:-1]};overflow-wrap:anywhere}}", 1)
    guide_html = guide_html.replace("</head>", '<link rel="stylesheet" href="assets/css/guide-theme.css?v=20261216-navigation"><script src="assets/js/guide-navigation.js" defer></script></head>', 1)
    soup = BeautifulSoup(guide_html, "html.parser")
    missing_ids = [h.get_text(" ", strip=True) for h in soup.select("h2,h3,h4") if not h.get("id")]
    if missing_ids:
        raise ValueError("Study guide headings missing IDs: " + "; ".join(missing_ids))
    domains = read_domains(soup)

    exam_soup = BeautifulSoup(exam_source.read_text(encoding="utf8"), "html.parser")
    scripts = [script.get_text() for script in exam_soup.find_all("script")]
    questions_source = extract_array(max(scripts, key=len), "Q")
    if not questions_source:
        raise ValueError("No practice questions found")

    domain_counts = [0] * len(domains)
    questions = []
    for index, item in enumerate(questions_source, 1):
        domain_index, topic, stem, options, correct_index, explanation = item
        if not 0 <= domain_index < len(domains):
            raise ValueError(f"Question {index} refers to an unknown domain")
        if len(options) < 2 or not 0 <= correct_index < len(options):
            raise ValueError(f"Question {index} has an invalid answer key")
        if not normalize(explanation):
            raise ValueError(f"Question {index} has no explanation")
        option_items = [
            {"id": f"opt-{LETTERS[option_index]}", "text": text}
            for option_index, text in enumerate(options)
        ]
        correct_answers = [f"opt-{LETTERS[correct_index]}"]
        questions.append({
            "id": f"ad0-e613-practice-{index:03d}",
            "chapterId": domains[domain_index]["chapterId"],
            "domainId": domains[domain_index]["id"],
            "topic": topic,
            "difficulty": "professional",
            "type": "multi" if len(correct_answers) > 1 else "single",
            "question": stem,
            "options": option_items,
            "correctAnswers": correct_answers,
            "explanation": explanation,
            "incorrectExplanations": {},
            "explanationSource": EXAM_SOURCE,
        })
        domain_counts[domain_index] += 1

    pdf_soup = BeautifulSoup(pdf_exam_source.read_text(encoding="utf8"), "html.parser")
    pdf_script = max((script.get_text() for script in pdf_soup.find_all("script")), key=len)
    if extract_array(pdf_script, "DOMAINS") != [domain["name"] for domain in domains]:
        raise ValueError("PDF test domains do not match the study guide")
    pdf_questions = extract_array(pdf_script, "Q", template_strings=True)
    if len(pdf_questions) != 50:
        raise ValueError(f"Expected 50 PDF test questions, found {len(pdf_questions)}")
    explained_soup = BeautifulSoup(explained_exam_source.read_text(encoding="utf8"), "html.parser")
    qdata = explained_soup.find("script", id="qdata")
    if qdata is None:
        raise ValueError("The explained practice exam has no qdata script")
    explained_questions = json.loads(qdata.string or qdata.get_text())
    if len(explained_questions) != 50:
        raise ValueError(f"Expected 50 explained practice questions, found {len(explained_questions)}")
    pdf_questions_by_stem = {question_key(item[1]): item for item in pdf_questions}
    explained_questions_by_stem = {question_key(item["q"]): item for item in explained_questions}
    if len(pdf_questions_by_stem) != 50 or set(pdf_questions_by_stem) != set(explained_questions_by_stem):
        raise ValueError("Explained practice questions do not match the existing 50-question set")
    explanations = load_explanations()
    for index, item in enumerate(pdf_questions, 1):
        if len(item) not in (4, 5):
            raise ValueError(f"PDF question {index} has an unexpected format")
        domain_index, original_stem, _, _, *metadata = item
        explained = explained_questions_by_stem[question_key(original_stem)]
        stem, options, answer_indices, explanation = explained["q"], explained["o"], explained["a"], explained["e"]
        if not isinstance(domain_index, int) or not 0 <= domain_index < len(domains):
            raise ValueError(f"PDF question {index} refers to an unknown domain")
        if not stem.strip() or not 2 <= len(options) <= len(LETTERS) or any(not option.strip() for option in options):
            raise ValueError(f"PDF question {index} has missing question or option text")
        if not answer_indices or len(set(answer_indices)) != len(answer_indices) or any(
            not isinstance(answer, int) or not 0 <= answer < len(options) for answer in answer_indices
        ):
            raise ValueError(f"PDF question {index} has an invalid answer key")
        if not isinstance(explained["n"], int) or not normalize(explanation):
            raise ValueError(f"PDF question {index} has an invalid source number or no explanation")
        question = {
            "id": f"ad0-e613-pdf-{index:03d}",
            "chapterId": domains[domain_index]["chapterId"],
            "domainId": domains[domain_index]["id"],
            "topic": domains[domain_index]["name"],
            "difficulty": "professional",
            "type": "multi" if len(answer_indices) > 1 else "single",
            "question": stem,
            "options": [{"id": f"opt-{LETTERS[i]}", "text": text} for i, text in enumerate(options)],
            "correctAnswers": [f"opt-{LETTERS[i]}" for i in answer_indices],
            "explanation": explanation,
            "incorrectExplanations": {},
            "explanationSource": EXPLAINED_EXAM_SOURCE,
        }
        if metadata:
            question["verification"] = metadata[0]
        questions.append(question)
        domain_counts[domain_index] += 1

    chapters = [{
        "id": domain["chapterId"],
        "title": domain["name"],
        "domain": domain["name"],
        "weight": domain["weight"],
        "overview": domain["overview"],
        "topics": [topic["title"] for topic in domain["topics"]],
        "content": "",
    } for domain in domains]
    exam = {
        "certificationId": CERT_ID,
        "code": "AD0-E613",
        "name": CERT_NAME,
        "specifications": {
            "totalQuestions": 50,
            "timeLimit": 100,
            "passingScore": 31,
            "delivery": "Online proctored",
            "unscoredQuestions": "Up to 5",
        },
        "passingThreshold": 0.62,
        "passingThresholdNeedsVerification": False,
        "domains": [{
            "id": domain["id"],
            "name": domain["name"],
            "weight": domain["weight"],
            "estimatedQuestions": 50 * domain["weight"] // 100,
            "keyTopics": [topic["title"] for topic in domain["topics"]],
        } for index, domain in enumerate(domains)],
    }

    (ROOT / GUIDE_OUTPUT).write_text(guide_html, encoding="utf8")
    data_dir = ROOT / "data" / CERT_ID
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "exam.json").write_text(json.dumps(exam, ensure_ascii=False, indent=2), encoding="utf8")
    (data_dir / "chapters.json").write_text(
        json.dumps({"certificationId": CERT_ID, "chapters": chapters}, ensure_ascii=False, indent=2),
        encoding="utf8",
    )
    (data_dir / "questions.json").write_text(
        json.dumps({"certificationId": CERT_ID, "questions": questions}, ensure_ascii=False, indent=2),
        encoding="utf8",
    )

    cert_entry = {
        "id": CERT_ID,
        "name": CERT_NAME,
        "code": "AD0-E613",
        "description": "Business-practitioner study track for account segmentation, buying groups, journeys, assets, analytics and administration in Journey Optimizer B2B Edition.",
        "contentAvailable": True,
        "examFile": f"data/{CERT_ID}/exam.json",
        "chaptersFile": f"data/{CERT_ID}/chapters.json",
        "questionsFile": f"data/{CERT_ID}/questions.json",
        "icon": "📘",
        "officialLinks": {
            "examDetails": CERT_URL,
            "certificationPortal": "https://certification.adobe.com/courses/1373",
            "examPrepGuide": "https://certification.adobe.com/courses/1377",
            "practiceTest": "https://certification.adobe.com/courses/1374",
        },
        "questionCount": len(questions),
    }
    existing_index = next((i for i, cert in enumerate(certifications) if cert["id"] == CERT_ID), None)
    if existing_index is None:
        certifications.append(cert_entry)
    else:
        certifications[existing_index].update(cert_entry)
    certifications_path.write_text(json.dumps(certifications, ensure_ascii=False, indent=2), encoding="utf8")

    print(f"AD0-E613: {len(chapters)} chapters, {len(questions)} questions")
    print("Domain allocation: " + ", ".join(str(count) for count in domain_counts))


if __name__ == "__main__":
    main()
