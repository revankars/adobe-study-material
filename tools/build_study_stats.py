#!/usr/bin/env python3
"""Adds studyChapters and studyTopics to every certification in data/certifications.json,
counted from its complete study guide. Run from the project root:

    python3 tools/build_study_stats.py
"""
import json, pathlib
from bs4 import BeautifulSoup, NavigableString, Tag

ROOT = pathlib.Path(__file__).resolve().parent.parent
GUIDE_FILES = {
    "ad0-e207": "Complete_Study_Guide_AD0-E207.html",
    "ad0-e408": "Complete_Study_Guide_AD0-E408.html",
    "ad0-e409": "Complete_Study_Guide_AD0-E409.html",
    "ad0-e608": "Complete_Study_Guide_AD0-E608.html",
    "ad0-e610": "Complete_Study_Guide_AD0-E610.html",
    "ad0-e607": "Complete_Study_Guide_AD0-E607.html",
    "ad0-e605": "Complete_Study_Guide_AD0-E615.html",
    "ad0-e606": "Complete_Study_Guide_AD0-E606.html",
    "ad0-e613": "Complete_Study_Guide_AD0-E613.html",
    "ad0-e604": "Complete_Study_Guide_AD0-E604.html",
    "ad2-e905": "Complete_Study_Guide_AD2-E905.html",
}
SKIP = {"start", "quiz", "check", "sources", "exam", "pitfalls", "plan", "labs"}

def guide_sections(filename):
    soup = BeautifulSoup((ROOT / filename).read_text(encoding="utf8"), "html.parser")
    subject = soup.select_one("section.subject")
    if subject is not None:
        parts = [p for p in subject.select(":scope > section.part")
                 if not (p.select_one(".kind") and p.select_one(".kind").get_text(strip=True) == "Practice")]
        return [{"id": p["id"], "title": p.select_one("h3").get_text(" ", strip=True),
                 "topics": [{"id": h["id"], "title": h.get_text(" ", strip=True)} for h in p.select("h4")]}
                for p in parts]
    sections = [s for s in soup.select("main section[id]") if s["id"] not in SKIP and s.find("h2")]
    if not sections:
        headings = soup.select("main h2[id^='section-']")
        result = []
        for heading in headings:
            topics = []
            sibling = heading.find_next_sibling()
            while sibling is not None and sibling.name != "h2":
                if sibling.name == "h3":
                    topics.append({"id": sibling["id"], "title": sibling.get_text(" ", strip=True)})
                sibling = sibling.find_next_sibling()
            result.append({"id": heading["id"], "title": heading.get_text(" ", strip=True), "topics": topics})
        return result
    return [{"id": s["id"], "title": s.find("h2").get_text(" ", strip=True),
             "topics": [{"id": h["id"], "title": h.get_text(" ", strip=True)} for h in s.select("h3")]}
            for s in sections]

def guide_search_entries(filename):
    soup = BeautifulSoup((ROOT / filename).read_text(encoding="utf8"), "html.parser")
    main = soup.find("main")
    if main is None:
        raise ValueError(f"No main content in {filename}")

    entries = []
    current = None
    section_title = ""
    for node in main.descendants:
        if any(parent.name in {"nav", "script", "style"} or "intoc" in parent.get("class", [])
               for parent in node.parents if isinstance(parent, Tag)):
            continue
        if isinstance(node, Tag):
            anchor = node.get("id")
            heading = None
            if anchor and node.name == "section":
                if "part" in node.get("class", []):
                    heading = node.select_one(":scope > header h3")
                else:
                    heading = node.find("h2", recursive=False)
            elif anchor and node.name in {"h2", "h3", "h4"}:
                heading = node
            if heading:
                title = heading.get_text(" ", strip=True)
                if node.name in {"section", "h2"}:
                    section_title = title
                current = {"id": anchor, "title": title, "section": section_title or title, "text": []}
                entries.append(current)
        elif isinstance(node, NavigableString) and current is not None:
            text = node.strip()
            if text:
                current["text"].append(text)
    for entry in entries:
        entry["text"] = " ".join(entry["text"])
    return entries

def main():
    path = ROOT / "data" / "certifications.json"
    certs = json.loads(path.read_text(encoding="utf8"))
    search_index = {}
    for cert in certs:
        sections = guide_sections(GUIDE_FILES[cert["id"]])
        search_index[cert["id"]] = guide_search_entries(GUIDE_FILES[cert["id"]])
        cert["studySections"] = sections
        cert["studyChapters"] = len(sections)
        cert["studyTopics"] = sum(len(section["topics"]) for section in sections)
        questions_path = ROOT / cert["questionsFile"]
        questions = json.loads(questions_path.read_text(encoding="utf8"))["questions"]
        cert["questionCount"] = len(questions)
        print(f'{cert["code"]}: {cert["studyChapters"]} guide sections, {cert["studyTopics"]} topics')
    path.write_text(json.dumps(certs, ensure_ascii=False, indent=2), encoding="utf8")
    (ROOT / "data" / "guide-search.json").write_text(
        json.dumps(search_index, ensure_ascii=False, indent=2), encoding="utf8")

if __name__ == "__main__":
    main()
