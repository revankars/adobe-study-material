import json
import unittest
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent


class CjaProfessionalImportTest(unittest.TestCase):
    def test_questions_match_supplied_source(self):
        source = ROOT / "original-sources/ad0-e610/CJA_Practice_Questions_Study_Guide.html"
        soup = BeautifulSoup(source.read_text(encoding="utf8"), "html.parser")
        cards = soup.select("article.card")
        bank = json.loads((ROOT / "data/ad0-e610/questions.json").read_text(encoding="utf8"))
        questions = [q for q in bank["questions"] if q["id"].startswith("ad0-e610-supplied-")]
        self.assertEqual(len(cards), 50)
        self.assertEqual(len(questions), 50)
        self.assertFalse(soup.select(".mine, .status"))
        for number, (card, question) in enumerate(zip(cards, questions), 1):
            with self.subTest(question=number):
                self.assertEqual(card["id"], f"q{number}")
                self.assertEqual(card.select_one(".qtext").get_text(" ", strip=True), question["question"])
                options = card.select(".opt")
                self.assertEqual(
                    [option.select_one(".otext").get_text(" ", strip=True) for option in options],
                    [option["text"] for option in question["options"]],
                )
                self.assertEqual(
                    [f"opt-{option.select_one('.ltr').get_text(strip=True).lower()}"
                     for option in options if "correct" in option.get("class", [])],
                    question["correctAnswers"],
                )
                self.assertTrue(question["explanation"])
                self.assertEqual(question["type"], "multi" if len(question["correctAnswers"]) > 1 else "single")


if __name__ == "__main__":
    unittest.main()
