import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import orbit_tdk_lookup, orbit_zemberek_candidates


class ZemberekCandidateTests(unittest.TestCase):
    def test_only_game_length_lexical_words_are_candidates(self):
        words, entries = orbit_zemberek_candidates.parse_dictionary("""
aba
aba [P:Adj]
Ali [P:Prop]
ab [P:Noun]
acil [P:Adj]
kâğıt
abc-def
ve [P:Conj]
""")
        self.assertEqual(entries, 3)
        self.assertEqual(words, {"ABA": {"Noun", "Adj"}, "ACİL": {"Adj"}})

    def test_pinned_dictionary_generates_review_only_a1_batch(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.object(orbit_zemberek_candidates, "ROOT", root):
                result = orbit_zemberek_candidates.main([
                    "--output", str(root / "all.tsv"),
                    "--first-batch", str(root / "a1.tsv"),
                    "--report", str(root / "report.json")])
            self.assertEqual(result, 0)
            report = json.loads((root / "report.json").read_text())
            self.assertEqual(report["autoApproved"], 0)
            self.assertEqual(report["tdkRequests"], 0)
            self.assertGreater(report["newPendingCandidates"], report["a1ReviewBatch"])


class TdkReviewTests(unittest.TestCase):
    def test_requires_editor_selection_and_missing_meaning(self):
        with tempfile.TemporaryDirectory() as directory:
            selected = Path(directory) / "selected.tsv"
            selected.write_text("word\tselected\tmeaningStatus\nABLA\tyes\tmissing\n"
                                "ACİL\tno\tmissing\nADA\tyes\tpresent\n")
            self.assertTrue(orbit_tdk_lookup.selected_missing(selected, "ABLA"))
            self.assertFalse(orbit_tdk_lookup.selected_missing(selected, "ACİL"))
            self.assertFalse(orbit_tdk_lookup.selected_missing(selected, "ADA"))

    def test_cached_lookup_never_calls_network(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            selected = root / "selected.tsv"
            selected.write_text("word\tselected\tmeaningStatus\nABLA\tyes\tmissing\n")
            cache = root / "cache"
            cache.mkdir()
            (cache / "ABLA.json").write_text(json.dumps({"word": "ABLA", "meanings": ["örnek"]}))
            with patch.object(orbit_tdk_lookup, "urlopen", side_effect=AssertionError("network")):
                self.assertEqual(orbit_tdk_lookup.main([
                    "--word", "abla", "--selected", str(selected),
                    "--cache-dir", str(cache), "--allow-network"]), 0)

    def test_response_requires_exact_headword(self):
        payload = [{"madde_duz": "başka", "anlamlarListe": [{"anlam": "yanlış"}]},
                   {"madde_duz": "abla", "anlamlarListe": [{"anlam": "örnek"}]}]
        self.assertEqual(orbit_tdk_lookup.parse_meanings(payload, "ABLA"), ["örnek"])


if __name__ == "__main__":
    unittest.main()
