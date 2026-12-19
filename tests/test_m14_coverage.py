"""Exercise M14 evidence validation without changing reports or invoking a compiler."""

import copy
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import algorithm_coverage as ac


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rows = json.loads(ac.DEFAULT.read_bytes())["algorithms"]
        cls.rows = {r["id"]: r for r in rows}
        cls.app = cls.rows["segment_beats"]
        cls.batch = cls.app["batch"]
        cls.app_path = ac.ROOT / ac.APPLICATIONS[1]
        cls.batch_path = ac.ROOT / ac.M14[1]
        cls.app_data = json.loads(cls.app_path.read_bytes())
        cls.batch_data = json.loads(cls.batch_path.read_bytes())

    def test_six_states(self):
        self.assertEqual(ac.stage(self.app), "VERIFIED")
        row = copy.deepcopy(self.app)
        row.pop("application")
        self.assertEqual(ac.stage(row), "TESTED")
        row.pop("batch")
        self.assertEqual(ac.stage(row), "IMPLEMENTED")
        row["library"]["partial"] = True
        self.assertEqual(ac.stage(row), "PARTIAL")
        row.update(library=None, manual=None)
        self.assertEqual(ac.stage(row), "DESIGNED")
        row["reference_only"] = True
        self.assertEqual(ac.stage(row), "NOT_STARTED")

    def test_no_credit_for_an_unrelated_api(self):
        row = copy.deepcopy(self.app)
        row["library"]["api"] = "seq_erase"
        with self.assertRaisesRegex(ValueError, "missing public call"):
            ac.stage(row)
        row["library"]["api"] = "_hidden"
        with self.assertRaisesRegex(ValueError, "missing public implementation"):
            ac.stage(row)

    def test_partial_scope_stays_partial(self):
        row = copy.deepcopy(self.app)
        row["library"]["partial"] = True
        with self.assertRaisesRegex(ValueError, "partial scope"):
            ac.stage(row)
        row.update(remaining="additional operations", scope_status="VERIFIED")
        self.assertEqual(ac.stage(row), "PARTIAL")

    def test_invalid_batch(self):
        original = Path.read_text
        for key in ("missing-tests", "stale-oracle", "stale-module", "wrong-compiler",
                    "different-input", "different-ezc", "different-profile", "different-cpp"):
            with self.subTest(key=key):
                data = copy.deepcopy(self.batch_data)
                group = data["groups"][self.batch]
                if key == "missing-tests":
                    group["cases"]["random"] = 0
                elif key == "stale-oracle":
                    group["oracle_sha256"] = "0" * 64
                elif key == "stale-module":
                    group["modules"].clear()
                elif key == "wrong-compiler":
                    data["compiler"] = "g++"
                elif key == "different-input":
                    group["input_sha256"] = "0" * 64
                elif key == "different-ezc":
                    data["ezc_sha256"] = "0" * 64
                elif key == "different-profile":
                    group["profiles"]["debug"]["stdout_sha256"] = "0" * 64
                else:
                    group["profiles"]["release"]["cpp_sha256"] = "0" * 64

                def read_text(path, *args, **kwargs):
                    if path == self.batch_path:
                        return json.dumps(data)
                    return original(path, *args, **kwargs)

                with patch.object(Path, "read_text", read_text), self.assertRaises(ValueError):
                    ac.native_batch.__wrapped__(self.batch)

    def test_invalid_application(self):
        original = Path.read_bytes
        for key in ("duplicate", "stale", "no-sample", "no-limit", "profile", "wrong-flags",
                    "repeat", "missing-binary", "median", "peak", "corpus", "accepted"):
            with self.subTest(key=key):
                data = copy.deepcopy(self.app_data)
                row = next(r for r in data["results"] if r["id"] == self.app["application"]["id"])
                release = row["profiles"]["release"]
                if key == "duplicate":
                    data["results"].append(row)
                elif key == "stale":
                    row["source_sha256"] = "0" * 64
                elif key == "no-sample":
                    row["cases"]["sample"] = 0
                elif key == "no-limit":
                    release["limit"].clear()
                elif key == "profile":
                    row["profiles"]["debug"]["limit"][0]["stdout_sha256"] = "0" * 64
                elif key == "wrong-flags":
                    release["flags"] = ["-O0"]
                elif key == "repeat":
                    release["limit"][1]["stdin_sha256"] = "0" * 64
                elif key == "missing-binary":
                    release["binary_sha256"] = ""
                elif key == "median":
                    release["median_wall_ns"] += 1
                elif key == "peak":
                    release["peak_bytes"] += 1
                elif key == "corpus":
                    row["corpus_sha256"] = "0" * 64
                else:
                    data["accepted_boj"] = True

                def read_bytes(path):
                    return json.dumps(data).encode() if path == self.app_path else original(path)

                with patch.object(Path, "read_bytes", read_bytes), self.assertRaises(ValueError):
                    ac.stage(self.app)

    def test_duplicate_and_local_paths(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            ac.pairs([("a", 1), ("a", 2)])
        with self.assertRaisesRegex(ValueError, "invalid evidence"):
            ac.evidence("local", "stdlib/../stdlib/data.ez")
        self.assertFalse(ac.calls("import ez.data\n# splay_rank(a,b)", "ez.data", {"splay_rank"}))


if __name__ == "__main__":
    unittest.main()
