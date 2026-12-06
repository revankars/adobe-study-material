import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from import_ajo_developer_pdf import extract_pdf_questions


class AjoDeveloperPdfTest(unittest.TestCase):
    def test_imported_questions_match_source(self):
        stored = json.loads((ROOT / "data/ad0-e606/questions.json").read_text())["questions"]
        imported = [question for question in stored if question["id"].startswith("ad0-e606-pdf-")]
        self.assertEqual(imported, extract_pdf_questions())
        self.assertEqual(len(imported), 50)
        self.assertEqual(sum(question["type"] == "multi" for question in imported), 4)
        self.assertEqual([question["id"] for question in imported if question.get("verification")],
                         ["ad0-e606-pdf-031"])
        self.assertIn('{% let d=now %}\n{% let m=now.getMonth(d)%}', imported[30]["options"][0]["text"])
        self.assertIn("for a cost of ${{product.priceTotal}}", imported[33]["options"][2]["text"])


if __name__ == "__main__":
    unittest.main()
