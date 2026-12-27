import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "orbit_import_words.py"
SPEC = importlib.util.spec_from_file_location("orbit_import_words", SCRIPT)
IMPORT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(IMPORT)


class WordImportTest(unittest.TestCase):
    def test_new_words_get_mongodb_generated_ids(self):
        script = IMPORT.mongo_script([{"word": "KALEM", "langCode": "tr"}])
        self.assertIn("$setOnInsert: {...document", script)
        self.assertNotIn("_id: 'tr:'", script)

    def test_insert_only_skips_every_existing_document(self):
        script = IMPORT.mongo_script([{"word": "KALEM", "langCode": "tr"}],
                                     insert_only=True)
        self.assertIn("const insertOnly = true;", script)
        self.assertIn("if (insertOnly) {\n        unchanged++;\n        continue;", script)

    def test_large_candidate_source_requires_insert_only(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "pool.tsv"
            source.write_text("word\tsource\nKALEM\tzemberek-gdd-2-7-v3\n",
                              encoding="utf-8")
            with self.assertRaises(SystemExit):
                IMPORT.main(["--source", str(source)])
            self.assertEqual(0, IMPORT.main(["--source", str(source),
                                             "--insert-only"]))

    def test_turkish_case_and_first_source_priority(self):
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory) / "frequency.csv"
            first.write_text("word,rank,tier,pos\nipek,123,1,noun\nışık,234,2,noun\n",
                             encoding="utf-8")
            second = Path(directory) / "known.jsonl"
            second.write_text(json.dumps({"word": "İPEK", "rank": 999,
                                          "tier": 3}) + "\n",
                              encoding="utf-8")
            rows = IMPORT.normalized_rows([first, second])
        self.assertEqual(["IŞIK", "İPEK"], [row["word"] for row in rows])
        self.assertEqual(123, rows[1]["rank"])
        self.assertEqual("frequency", rows[1]["source"])
        self.assertNotIn("status", rows[1])
        self.assertNotIn("source", rows[1]["_updateFields"])

    def test_rejects_invalid_tier_and_dry_run_never_calls_docker(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "words.json"
            source.write_text(json.dumps([{"word": "KALEM", "tier": 4}]),
                              encoding="utf-8")
            with self.assertRaises(ValueError):
                IMPORT.normalized_rows([source])
            source.write_text(json.dumps([{"word": "KALEM", "tier": 1}]),
                              encoding="utf-8")
            with patch.object(IMPORT.subprocess, "run") as run:
                self.assertEqual(0, IMPORT.main(["--source", str(source)]))
                run.assert_not_called()

    def test_cefr_label_derives_tier_and_preserves_existing_source(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "labels.tsv"
            source.write_text("word\tcefrLevel\nkalem\tC1\n", encoding="utf-8")
            row = IMPORT.normalized_rows([source])[0]
        self.assertEqual(3, row["tier"])
        self.assertEqual("C1", row["cefrLevel"])
        self.assertNotIn("source", row["_updateFields"])
        self.assertIn("tier", row["_updateFields"])


if __name__ == "__main__":
    unittest.main()
