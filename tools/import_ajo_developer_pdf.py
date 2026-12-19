#!/usr/bin/env python3
"""Import the supplied AJO Developer PDF-derived practice questions."""
import ast
import json
import pathlib
import re

from bs4 import BeautifulSoup

from import_ajo_b2b import extract_array
from apply_practice_explanations import apply_explanation, load_explanations

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCE = "AJO-Developer-Practice-Test-from-PDF.html"
SECTIONS = [
    ("Administration and Configuration", "admin", "domain-1"),
    ("Journey Orchestration", "journeys", "domain-2"),
    ("Offer Decisioning", "offers", "domain-3"),
    ("Content Authoring and Channels", "content", "domain-4"),
    ("Data Modeling and Platform", "data", "domain-5"),
]


def expand_code_options(script):
    def template(name, parameters):
        pattern = rf"const {name}=\({parameters}\)=>`((?:\\.|[^`])*)`;"
        match = re.search(pattern, script, re.S)
        if not match:
            raise ValueError(f"Missing or unexpected {name} template")
        return match.group(1)

    date_template = template("dateCode", "nowExpr,monthExpr,lastLine")
    sms_template = template("smsCode", "p,fields")

    def expand(template_text, replacements):
        template_text = template_text.replace(r"\$", "\0")
        def substitute(match):
            key = match.group(1)
            if key not in replacements:
                raise ValueError(f"Unexpected template expression: {key}")
            return replacements[key]
        result = re.sub(r"\$\{([^}]+)\}", substitute, template_text).replace("\0", "$")
        if "\\" in result:
            raise ValueError("Unexpected escape in code option")
        return json.dumps(result, ensure_ascii=False)

    literal = r"'(?:[^'\\]|\\.)*'"
    date_call = rf"dateCode\(({literal}),({literal}),({literal})\)"
    sms_call = rf"smsCode\(({literal}),\[({literal}),({literal}),({literal}),({literal})\]\)"
    script = re.sub(date_call, lambda m: expand(date_template, dict(zip(
        ("nowExpr", "monthExpr", "lastLine"), (ast.literal_eval(arg) for arg in m.groups())))), script)
    script = re.sub(sms_call, lambda m: expand(sms_template, {
        f"fields[{index}]": ast.literal_eval(value)
        for index, value in enumerate(m.groups()[1:])
    }), script)
    return script


def extract_pdf_questions():
    soup = BeautifulSoup((ROOT / "original-sources" / SOURCE).read_text(encoding="utf8"), "html.parser")
    script = max((node.get_text() for node in soup.find_all("script")), key=len)
    if extract_array(script, "SECTIONS") != [section[0] for section in SECTIONS]:
        raise ValueError("Unexpected source section labels")
    rows = extract_array(expand_code_options(script), "Q", template_strings=True)
    if len(rows) != 50:
        raise ValueError(f"Expected 50 questions, found {len(rows)}")
    questions = []
    explanations = load_explanations()
    for index, row in enumerate(rows, 1):
        if not 4 <= len(row) <= 6:
            raise ValueError(f"Unexpected format for question {index}")
        section, stem, options, answers = row[:4]
        if not isinstance(section, int) or not 0 <= section < len(SECTIONS):
            raise ValueError(f"Unknown section for question {index}")
        if not isinstance(stem, str) or not stem.strip() or not 2 <= len(options) <= 26:
            raise ValueError(f"Incomplete question {index}")
        if any(not isinstance(option, str) or not option.strip() for option in options):
            raise ValueError(f"Missing option for question {index}")
        if not answers or len(set(answers)) != len(answers) or any(
            not isinstance(answer, int) or not 0 <= answer < len(options) for answer in answers
        ):
            raise ValueError(f"Invalid answer key for question {index}")
        topic, chapter_id, domain_id = SECTIONS[section]
        question = {
            "id": f"ad0-e606-pdf-{index:03d}", "chapterId": chapter_id,
            "domainId": domain_id, "topic": topic, "difficulty": "expert",
            "type": "multi" if len(answers) > 1 else "single", "question": stem,
            "options": [{"id": f"opt-{chr(97 + i)}", "text": option} for i, option in enumerate(options)],
            "correctAnswers": [f"opt-{chr(97 + answer)}" for answer in answers],
            "incorrectExplanations": {}, "explanationSource": SOURCE,
        }
        apply_explanation(question, explanations)
        if len(row) >= 5 and row[4]:
            question["verification"] = row[4]
        if len(row) >= 6 and row[5]:
            question["codeOptions"] = True
        questions.append(question)
    return questions


def add_domain_ids(exam):
    expected_names = [
        "Administration and configuration", "Journey orchestration", "Offer decisioning",
        "Content authoring", "Data modeling",
    ]
    domains = [domain for domain in exam["domains"] if domain.get("id") is not None or domain.get("name") != "Other / unassigned"]
    if [domain["name"] for domain in domains] != expected_names:
        raise ValueError("Existing exam domains do not match the supplied question sections")
    for domain, (_, _, domain_id) in zip(domains, SECTIONS):
        domain["id"] = domain_id
    domains.append({"id": None, "name": "Other / unassigned"})
    exam["domains"] = domains


def main():
    data_dir = ROOT / "data" / "ad0-e606"
    questions_path = data_dir / "questions.json"
    question_data = json.loads(questions_path.read_text(encoding="utf8"))
    existing = [q for q in question_data["questions"] if not q["id"].startswith("ad0-e606-pdf-")]
    imported = extract_pdf_questions()
    seen = set()
    for question in existing + imported:
        key = (question["question"].strip(), tuple(option["text"].strip() for option in question["options"]))
        if key in seen:
            raise ValueError(f"Duplicate question: {question['id']}")
        seen.add(key)
    question_data["questions"] = existing + imported
    exam_path = data_dir / "exam.json"
    exam = json.loads(exam_path.read_text(encoding="utf8"))
    add_domain_ids(exam)
    certifications_path = ROOT / "data" / "certifications.json"
    certifications = json.loads(certifications_path.read_text(encoding="utf8"))
    cert = next(item for item in certifications if item["id"] == "ad0-e606")
    cert["questionCount"] = len(question_data["questions"])
    for path, data in ((questions_path, question_data), (exam_path, exam), (certifications_path, certifications)):
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(f"AD0-E606: retained {len(existing)} questions; added {len(imported)} PDF-derived questions")


if __name__ == "__main__":
    main()
