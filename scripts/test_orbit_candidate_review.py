import csv
import json
from pathlib import Path
import unittest

from scripts.orbit_review_candidates import classify


WORDS = Path(__file__).resolve().parents[1] / "words"


def read_tsv(name):
    with (WORDS / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


class CandidateReviewTests(unittest.TestCase):
    def test_exclusion_and_conflict_override_existing_clue(self):
        self.assertEqual(classify("TEST", "A1", "Deneme sözcüğü", 1,
                                  {"TEST"}, set()), ("blocked", "explicit_exclusion"))
        self.assertEqual(classify("TEST", "A1", "Deneme sözcüğü", 1,
                                  set(), {"TEST"}), ("pending", "cefr_conflict"))

    def test_selected_source_matches_full_review(self):
        candidates = read_tsv("zemberek-candidates.tsv")
        decisions = read_tsv("zemberek-review-decisions.tsv")
        selected = read_tsv("orbit-reviewed-v2.tsv")
        report = json.loads((WORDS / "zemberek-review-report.json").read_text())
        self.assertEqual(len(candidates), len(decisions))
        self.assertEqual({row["word"] for row in candidates},
                         {row["word"] for row in decisions})
        self.assertEqual({row["word"] for row in selected},
                         {row["word"] for row in decisions
                          if row["decision"] == "selected"})
        self.assertTrue(all(row["battlePuzzleCount"] != "0" and
                            row["clueAvailable"] == "yes" and
                            row["cefrSuggestion"] in {"A1", "A2", "B1", "B2", "C1"}
                            for row in decisions if row["decision"] == "selected"))
        self.assertEqual(report["selectedForImport"], len(selected))
        self.assertEqual(report["tdkRequests"], 0)


if __name__ == "__main__":
    unittest.main()
