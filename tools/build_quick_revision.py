#!/usr/bin/env python3
"""Builds data/<cert>/quick-revision.json: a short summary of each study part.

Each point is the first sentence of one section in the complete study guide, with a link
(anchor) back to that section. Run from the project root:

    python3 tools/build_quick_revision.py
"""
import json, pathlib, re
from bs4 import BeautifulSoup

ROOT = pathlib.Path(__file__).resolve().parent.parent
GUIDES = {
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
MAX_POINT = 190

def clean(text):
    text = re.sub(r"\[[^\]]*\]", "", text)               # drop [Verified] / [VERIFY] tags
    text = re.sub(r"\s+", " ", text).strip()
    return text

def first_sentence(text):
    text = clean(text)
    m = re.match(r"(.+?[.!?])(\s|$)", text)
    sentence = m.group(1) if m else text
    if len(sentence) > MAX_POINT:
        sentence = sentence[:MAX_POINT].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return sentence

def section_text(heading):
    """Text of the paragraphs that belong to a heading, up to the next heading."""
    out, node = [], heading.find_next_sibling()
    while node is not None and node.name not in ("h4", "h3", "h2", "section"):
        if node.name in ("p", "li"):
            out.append(node.get_text(" ", strip=True))
        elif node.name in ("ul", "ol", "div", "details"):
            for p in node.select("p, li"):
                out.append(p.get_text(" ", strip=True))
        node = node.find_next_sibling()
    return [t for t in out if len(t) > 30]

def build_heading_sections(soup):
    parts_out = []
    for heading in soup.select("main h2[id^='section-']"):
        title = clean(heading.get_text(" ", strip=True))
        points = []
        node = heading.find_next_sibling()
        while node is not None and node.name != "h2":
            if node.name == "h3" and node.get("id"):
                paragraphs = [p for p in section_text(node) if not clean(p).endswith(":")]
                if paragraphs:
                    points.append({"text": first_sentence(paragraphs[0]), "anchor": node["id"]})
            node = node.find_next_sibling()
        if points:
            parts_out.append({"id": heading["id"], "title": title, "points": points})
    return parts_out

def build_plain(soup):
    """Guides written as plain sections: each <section id> is a part, each <h3> a point."""
    parts_out = []
    for section in soup.select("main section[id]"):
        if section["id"] in ("start", "quiz", "check", "sources"):
            continue
        h2 = section.find("h2")
        if not h2:
            continue
        title = clean(h2.get_text(" ", strip=True))
        points = []
        for h3 in section.find_all("h3"):
            node, text = h3.find_next_sibling(), ""
            while node is not None and node.name not in ("h3", "h2", "section"):
                if node.name == "p":
                    t = clean(node.get_text(" ", strip=True))
                    if len(t) > 30 and not t.endswith(":"):
                        text = t
                        break
                node = node.find_next_sibling()
            if text and h3.get("id"):
                points.append({"text": first_sentence(text), "anchor": h3["id"]})
        if points:
            parts_out.append({"id": section["id"], "title": title, "points": points})
    return parts_out

def build(cert, filename):
    soup = BeautifulSoup((ROOT / filename).read_text(encoding="utf8"), "html.parser")
    subject = soup.select_one("section.subject")
    if subject is None:
        parts_out = build_plain(soup)
        if not parts_out:
            parts_out = build_heading_sections(soup)
        data = {"certificationId": cert, "guide": filename, "parts": parts_out}
        out = ROOT / "data" / cert / "quick-revision.json"
        out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")
        return out, len(parts_out), sum(len(p["points"]) for p in parts_out)
    parts_out = []
    for part in subject.select(":scope > section.part"):
        kind = part.select_one(".kind")
        if kind and kind.get_text(strip=True) == "Practice":
            continue
        title = clean(part.select_one("h3").get_text(" ", strip=True))
        points = []
        for h4 in part.select("h4[id]"):
            paras = [p for p in section_text(h4) if not clean(p).endswith(":")]
            if not paras:
                continue
            points.append({"text": first_sentence(paras[0]), "anchor": h4["id"]})
        if points:
            parts_out.append({"id": part["id"], "title": title, "points": points})
    data = {"certificationId": cert, "guide": filename, "parts": parts_out}
    out = ROOT / "data" / cert / "quick-revision.json"
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")
    return out, len(parts_out), sum(len(p["points"]) for p in parts_out)

if __name__ == "__main__":
    for cert, filename in GUIDES.items():
        out, parts, points = build(cert, filename)
        print(f"{cert}: {parts} parts, {points} points -> {out.relative_to(ROOT)}")
