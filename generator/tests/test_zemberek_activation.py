import unittest

from scripts.orbit_activate_zemberek_pool import difficulty, local_uri, plan


class ZemberekActivationTest(unittest.TestCase):
    def test_frequency_tiers_and_unranked_words(self):
        for rank, tier in (("1", 1), ("5000", 1), ("5001", 2),
                           ("15000", 2), ("15001", 3), ("", 3)):
            with self.subTest(rank=rank):
                self.assertEqual(tier, difficulty({"word": "DENEME", "rank": rank,
                                                    "tier": str(tier) if rank and int(rank) <= 30000 else ""}))

    def test_preserves_editor_decisions(self):
        rows = [{"word": word, "rank": "123", "tier": "1"}
                for word in ("A", "B", "C", "D")]
        existing = {
            "A": {"word": "A", "source": "zemberek-gdd-2-7-v3", "status": "pending"},
            "B": {"word": "B", "source": "zemberek-gdd-2-7-v3", "status": "blocked"},
            "C": {"word": "C", "source": "manual", "status": "pending"},
        }
        changes, skipped, tiers = plan(rows, existing)
        self.assertEqual(["A", "D"], [row["word"] for row, _, _ in changes])
        self.assertEqual({"blocked": 1, "pending": 1}, dict(skipped))
        self.assertEqual({1: 2}, dict(tiers))

    def test_only_local_orbit_database_can_be_written(self):
        local_uri("mongodb://127.0.0.1:27020/orbit_bundle?directConnection=true")
        with self.assertRaises(ValueError):
            local_uri("mongodb://example.com:27020/orbit_bundle")
        with self.assertRaises(ValueError):
            local_uri("mongodb://127.0.0.1:27020/other")


if __name__ == "__main__":
    unittest.main()
