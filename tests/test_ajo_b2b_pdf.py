import json
import pathlib
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import import_ajo_b2b


class AjoB2bPdfTest(unittest.TestCase):
    def test_import_retains_authored_explanations_and_source_answers(self):
        stored = json.loads((ROOT / "data/ad0-e613/questions.json").read_text())["questions"]
        expected = [question for question in stored if question["id"].startswith("ad0-e613-pdf-")]
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            source = root / "original-sources"
            source.mkdir()
            (root / "data").mkdir()
            for name in (
                import_ajo_b2b.GUIDE_SOURCE,
                import_ajo_b2b.EXAM_SOURCE,
                import_ajo_b2b.PDF_EXAM_SOURCE,
                import_ajo_b2b.EXPLAINED_EXAM_SOURCE,
            ):
                shutil.copyfile(ROOT / "original-sources" / name, source / name)
            shutil.copyfile(ROOT / "data/certifications.json", root / "data/certifications.json")
            with patch.object(import_ajo_b2b, "ROOT", root), patch.object(import_ajo_b2b, "SOURCE", source):
                import_ajo_b2b.main()
            imported = json.loads((root / "data/ad0-e613/questions.json").read_text())["questions"]
            imported = [question for question in imported if question["id"].startswith("ad0-e613-pdf-")]
        self.assertEqual(len(imported), 50)
        self.assertEqual(imported, expected)


if __name__ == "__main__":
    unittest.main()
