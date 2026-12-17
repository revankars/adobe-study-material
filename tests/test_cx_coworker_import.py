import json
import pathlib
import re
import unittest

from bs4 import BeautifulSoup

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCE = ROOT / "original-sources"


class CxCoworkerImportTest(unittest.TestCase):
    def test_guide_text_and_heading_anchors_are_preserved(self):
        source = BeautifulSoup((SOURCE / "AD2-E905_Study_Material.html").read_text(), "html.parser")
        guide = BeautifulSoup((ROOT / "Complete_Study_Guide_AD2-E905.html").read_text(), "html.parser")
        self.assertEqual(source.get_text(" ", strip=True), guide.get_text(" ", strip=True))
        ids = [node["id"] for node in guide.select("[id]")]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(heading.get("id") for heading in guide.select("h2, h3, h4")))
        self.assertIsNotNone(guide.select_one('link[href="assets/css/guide-theme.css?v=20261216-navigation"]'))

    def test_all_questions_match_source(self):
        source = (SOURCE / "AD2-E905_Practice_Test.html").read_text()
        match = re.search(r"\bconst\s+questions\s*=\s*", source)
        self.assertIsNotNone(match)
        rows, _ = json.JSONDecoder().raw_decode(source[match.end():])
        questions = json.loads((ROOT / "data/ad2-e905/questions.json").read_text())["questions"]
        self.assertEqual(len(rows), 30)
        self.assertEqual(len(questions), len(rows))
        for row, question in zip(rows, questions):
            self.assertEqual(question["question"], row["q"])
            self.assertEqual([option["text"] for option in question["options"]], row["o"])
            self.assertEqual(question["correctAnswers"], [question["options"][row["a"]]["id"]])
            self.assertEqual(question["explanation"], row["e"])
            self.assertEqual(question["domainId"], f'domain-{row["d"]}')


if __name__ == "__main__":
    unittest.main()
