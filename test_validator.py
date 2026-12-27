import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from medora_qbank import main, read_bank, validate

EXAMPLES = Path(__file__).parent / "examples"


class ValidatorTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_valid_json(self):
        self.assertEqual(validate(read_bank(EXAMPLES / "valid.json"), EXAMPLES),
                         {"records": 1, "errors": 0, "issues": []})

    def test_invalid_csv(self):
        report = validate(read_bank(EXAMPLES / "invalid.csv"), EXAMPLES)
        self.assertEqual(report["issues"][0]["first_row"], 1)
        self.assertEqual([issue["code"] for issue in report["issues"]],
                         ["duplicate_question", "invalid_options", "missing_answer",
                          "broken_image", "invalid_answer"])

    def test_csv_quotes(self):
        path = self.root / "test.csv"
        path.write_text('question,option_A,option_B,answer\n"One, two?",3,4,a\n')
        self.assertEqual(validate(read_bank(path), self.root)["errors"], 0)

    def test_bad_rows(self):
        rows = [None, {"question": " ", "options": []},
                {"question": "Q", "options": {"a": " ", "b": 1}, "answer": "Z"}]
        self.assertEqual(validate(rows, self.root)["errors"], 6)
        self.assertEqual(validate([], self.root)["errors"], 1)

    def test_images(self):
        (self.root / "empty").touch()
        for image in ["../file", "https://example.org/img", "empty", 3, "."]:
            row = dict(read_bank(EXAMPLES / "valid.json")[0], image=image)
            self.assertEqual(validate([row], self.root)["issues"][0]["code"], "broken_image")

    def test_malformed(self):
        for name, data in [("x.json", "{"), ("y.json", "{}"), ("x.csv", "question,a\nx"),
                           ("y.csv", "question,question"), ("z.txt", "x")]:
            path = self.root / name
            path.write_text(data)
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as err:
                main([str(path)])
            self.assertEqual(err.exception.code, 2)

    def test_report(self):
        path = self.root / "report.json"
        args = [str(EXAMPLES / "invalid.csv"), "--report", str(path)]
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main(args), 1)
        self.assertEqual(json.loads(path.read_text()), json.loads(output.getvalue()))
        self.assertNotIn("plus", path.read_text())
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            main(args)
