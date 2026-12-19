"""File identity and failure paths. Only temporary test sources are writable here."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


class Cli(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="al cli ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "task.al"
        self.source.write_bytes(b"print 7\r\n")
        self.before = self.source.read_bytes()

    def invoke(self, *args, code=1):
        result = subprocess.run([ALC, *args], cwd=self.root, capture_output=True, timeout=20)
        self.assertEqual(result.returncode, code, result.stderr)
        self.assertEqual(self.source.read_bytes(), self.before)
        if code:
            self.assertTrue(result.stderr)
            self.assertFalse(result.stdout)
        return result

    def test_aliases(self):
        (self.root / "nested").mkdir()
        for other in ("task.al", "./task.al", "nested/../task.al", self.source):
            with self.subTest(other=other):
                self.invoke("emit", "task.al", "-o", other)

    def test_hard_link(self):
        try:
            os.link(self.source, self.root / "alias.cpp")
        except OSError as error:
            self.skipTest(str(error))
        self.invoke("emit", "task.al", "-o", "alias.cpp")

    def test_existing_output_survives_error(self):
        out = self.root / "answer.cpp"
        out.write_bytes(b"previous")
        (self.root / "bad.al").write_bytes(b"print nope\n")
        self.invoke("emit", "bad.al", "-o", out)
        self.invoke("emit", "missing.al", "-o", out)
        self.invoke("check", "task.al", "-o", out)
        self.assertEqual(out.read_bytes(), b"previous")

    def test_unwritable_paths(self):
        self.invoke("emit", "task.al", "-o", "")
        self.invoke("emit", "task.al", "-o", "absent/out.cpp")
        self.invoke("emit", "task.al", "-o", self.root)

    def test_success(self):
        self.assertEqual(self.invoke("check", "task.al", code=0).stdout, b"")
        out = self.root / "answer file.cpp"
        out.write_bytes(b"previous")
        self.invoke("emit", "task.al", "-o", out, code=0)
        self.assertEqual(out.read_bytes(), self.invoke("emit", self.source, code=0).stdout)
        self.assertIn(b"int main()", out.read_bytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--alc", type=Path, required=True)
    ALC = parser.parse_args().alc.resolve()
    unittest.main(argv=[__file__])
