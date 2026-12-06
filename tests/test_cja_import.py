import json
import pathlib
import re
import unittest

from bs4 import BeautifulSoup

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCE = ROOT / "original-sources"


class CjaImportTest(unittest.TestCase):
    def test_guide_text_and_anchors_are_preserved(self):
        original = BeautifulSoup((SOURCE / "CJA_Developer_Expert_Comprehensive_Study_Guide.html").read_text(), "html.parser")
        guide = BeautifulSoup((ROOT / "Complete_Study_Guide_AD0-E604.html").read_text(), "html.parser")
        self.assertEqual(original.get_text(" ", strip=True), guide.get_text(" ", strip=True))
        ids = [node["id"] for node in guide.select("[id]")]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(heading.get("id") for heading in guide.select("h2, h3, h4")))
        for link in guide.select('a[href^="#"]'):
            self.assertIn(link["href"][1:], ids)

    def test_questions_match_supplied_wording_options_keys_and_explanations(self):
        source = BeautifulSoup((SOURCE / "CJA_Developer_Expert_102_Scenario_Practice_Exam.html").read_text(), "html.parser")
        questions = json.loads((ROOT / "data/ad0-e604/questions.json").read_text())["questions"]
        by_id = {question["id"]: question for question in questions}
        self.assertEqual(len(by_id), 102)
        for item in source.select("section.question"):
            number = int(item["id"].split("-")[-1])
            question = by_id[f"ad0-e604-practice-{number:03d}"]
            stem = re.sub(rf"^{number}\.\s*", "", item.h3.get_text(" ", strip=True))
            options = [label.span.get_text(" ", strip=True)[2:].strip() for label in item.select("label.option")]
            self.assertEqual(question["question"], stem)
            self.assertEqual([option["text"] for option in question["options"]], options)
            self.assertEqual(question["correctAnswers"], [question["options"][int(item["data-answer"])]["id"]])
            self.assertEqual(question["explanation"], item["data-explanation"])
            self.assertEqual(question["topic"], item["data-domain"])


if __name__ == "__main__":
    unittest.main()
