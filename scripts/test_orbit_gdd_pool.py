import csv
import json
from pathlib import Path
import tempfile
import unittest

from scripts import orbit_build_zemberek_pool as pool


class GddPoolTests(unittest.TestCase):
    def test_turkish_normalization_and_verb_tag(self):
        self.assertEqual("KAĞIT", pool.normalize("kâğıt"))
        self.assertEqual("Verb", pool.part_of_speech("anlamak"))
        self.assertEqual("Adj", pool.part_of_speech("açık [P:Adj]"))
        self.assertFalse(pool.lexical("İSTANBUL"))

    def test_pinned_sources_create_pending_2_to_7_pool(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "pool.tsv"
            report_file = Path(directory) / "report.json"
            excluded_file = Path(directory) / "excluded.tsv"
            self.assertEqual(0, pool.main(["--output", str(output),
                                           "--report", str(report_file),
                                           "--excluded-output", str(excluded_file)]))
            with output.open(encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle, delimiter="\t"))
            report = json.loads(report_file.read_text(encoding="utf-8"))
            with excluded_file.open(encoding="utf-8", newline="") as handle:
                excluded_rows = list(csv.DictReader(handle, delimiter="\t"))
        self.assertEqual(12327, len(rows))
        self.assertEqual(len(rows), len({row["word"] for row in rows}))
        self.assertTrue(all(2 <= len(row["word"]) <= 7 and
                            row["reviewStatus"] == "pending" for row in rows))
        self.assertEqual(0, report["tdkRequests"])
        self.assertEqual(2916, report["gddRankEligible"])
        self.assertEqual(3326, len(excluded_rows))
        self.assertFalse({row["word"] for row in rows} &
                         {row["word"] for row in excluded_rows})


if __name__ == "__main__":
    unittest.main()
