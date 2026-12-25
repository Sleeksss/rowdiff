import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from rowdiff import CellChange, DataError, compare
from rowdiff.cli import main


class RowdiffTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.old = Path(folder.name) / "old.csv"
        self.new = Path(folder.name) / "new.csv"

    def diff(self, old, new):
        self.old.write_bytes(old.encode("utf-8"))
        self.new.write_bytes(new.encode("utf-8"))
        return compare(self.old, self.new, key="id")

    def test_reordering_and_bom(self):
        result = self.diff("id,name\na,Tea\nb,Jam\n", "\ufeffname,id\r\nJam,b\r\nTea,a\r\n")
        self.assertFalse(result.added or result.removed or result.changed)

    def test_literal_values_and_key_replacement(self):
        result = self.diff("id,count,unit\n001,09,cm\n1,2,m\n",
                           "id,count,unit\n001,9, cm\n01,2,m\n")
        self.assertEqual(result.changed["001"], [
            CellChange("count", "09", "9"), CellChange("unit", "cm", " cm")
        ])
        self.assertEqual(result.added["01"]["count"], "2")
        self.assertEqual(result.removed["1"]["unit"], "m")

    def test_quoted_multiline_and_commas(self):
        result = self.diff('id,note\na,"hi,\nthere"\n', 'id,note\na,"hi, ""Sam"""\n')
        self.assertEqual(result.changed["a"], [CellChange("note", "hi,\nthere", 'hi, "Sam"')])

    def test_header_only(self):
        self.assertEqual(self.diff("id\n", "id\nx\n").added, {"x": {"id": "x"}})

    def test_duplicate_key_after_multiline(self):
        with self.assertRaisesRegex(DataError, r"new.csv:4: duplicate key .*first seen on line 2"):
            self.diff("id,note\n", 'id,note\na,"one\ntwo"\na,three\n')

    def test_schema_drift(self):
        with self.assertRaisesRegex(DataError, r"added \['fresh'\], missing \['original'\]"):
            self.diff("id,original\n", "fresh,id\n")

    def test_invalid_inputs(self):
        cases = [
            ("", "header"), ("id,id\n", "duplicate column"), ("id,\n", "nonblank"),
            ("name\n", "key column"), ("id\n \n", "new.csv:2: blank key"),
            ("id\nx,y\n", "expected 1 fields"), ('id\n"unfinished', "new.csv:2:"),
        ]
        for content, message in cases:
            with self.subTest(content=content), self.assertRaisesRegex(DataError, message):
                self.diff("id\n", content)

    def test_cli_failure_has_no_partial_report(self):
        self.old.write_bytes(b"id\none\ntwo\n")
        self.new.write_bytes(b"id\n\xff\n")
        output, errors = io.StringIO(), io.StringIO()
        with redirect_stderr(errors), redirect_stdout(output):
            self.assertEqual(main([str(self.old), str(self.new), "--key", "id"]), 2)
        self.assertIn("UTF-8", errors.getvalue())
        self.assertEqual(output.getvalue(), "")

    def test_documented_example(self):
        examples = Path(__file__).resolve().parents[1] / "examples"
        output = io.StringIO()
        with redirect_stdout(output):
            status = main([str(examples / "enrollment-old.csv"),
                           str(examples / "enrollment-new.csv"), "--key", "department"])
        self.assertEqual(status, 0)
        self.assertEqual(output.getvalue(),
                         "Changed  Economics  enrollment: 240 → 248\n"
                         "Added    Public Policy  enrollment: 85\n\n"
                         "1 added · 0 removed · 1 changed\n")
