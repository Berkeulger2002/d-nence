import json
from collections import Counter
import tempfile
import unittest
from datetime import date
from pathlib import Path

from generator import cli as generator


class GenerationWordsTest(unittest.TestCase):
    @staticmethod
    def demo_words():
        path = Path(__file__).resolve().parents[2] / "backend" / "test-fixtures" / "demo-words.json"
        return json.loads(path.read_text(encoding="utf-8"))["words"]

    def test_approved_source_excludes_recent_and_keeps_tiers(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "words.json"
            path.write_text(json.dumps({
                "wordListVersion": "words-test",
                "words": [
                    {"word": "İPEK", "tier": 1},
                    {"word": "ŞEKER", "tier": 2},
                    {"word": "KÜREK", "tier": 3},
                    {"word": "YEDİLİK", "tier": 1},
                ],
                "excluded": ["ŞEKER"],
            }), encoding="utf-8")
            lexicon, tiers, version, excluded_count = generator.load_approved_words(path)
            self.assertEqual(("İPEK",), tuple(lexicon[4]))
            self.assertEqual(("KÜREK",), tuple(lexicon[5]))
            self.assertNotIn(7, lexicon)
            self.assertEqual(1, tiers["İPEK"])
            self.assertEqual("words-test", version)
            self.assertEqual(1, excluded_count)

    def test_empty_after_exclusion_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "words.json"
            path.write_text(json.dumps({
                "wordListVersion": "words-test",
                "words": [{"word": "İPEK", "tier": 1}],
                "excluded": ["İPEK"],
            }), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Onaylı"):
                generator.load_approved_words(path)

    def test_old_published_word_is_still_excluded(self):
        snapshot = {"words": [{"word": "İPEK", "tier": 1},
                              {"word": "KÜREK", "tier": 3}],
                    "levels": [{"date": "2020-01-01", "solution": list("İPEK"),
                                "words": [{"cells": [0, 1, 2, 3]}]}]}
        lexicon, _, _, excluded = generator.source_for_day(snapshot, date(2026, 12, 20))
        self.assertNotIn("İPEK", lexicon[4])
        self.assertEqual(1, excluded)

    def test_generator_uses_supplied_words_and_reports_metadata(self):
        available = {length: tuple(word for word in self.demo_words()
                                   if len(word) == length and word != "MERAK")
                     for length in range(3, 7)}
        tiers = {word: index % 3 + 1 for index, word in
                 enumerate(word for words in available.values() for word in words)}
        metadata = {
            "wordListVersion": "words-test", "seed": 42,
            "method": "shuffle", "generatorVersion": "mixed-v6",
            "recentWordsExcluded": 1,
            "generatedAt": "2026-12-03T00:00:00Z",
        }
        level = generator.generate(42, family="freeform", lexicon=available,
                                   tiers=tiers, generation_metadata=metadata)
        self.assertEqual(5, len(level["words"]))
        self.assertTrue(15 <= len(level["cells"]) <= 20)
        self.assertTrue(all(3 <= len(word["cells"]) <= 6 for word in level["words"]))
        self.assertNotIn("MERAK", level["generation"]["words"])
        self.assertEqual({1: 2, 2: 2, 3: 1},
                         dict(Counter(level["generation"]["wordTiers"])))
        self.assertEqual("words-test", level["generation"]["wordListVersion"])
        generator.check_candidate(level)


if __name__ == "__main__":
    unittest.main()
