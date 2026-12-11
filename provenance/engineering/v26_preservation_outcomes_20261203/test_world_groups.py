"""Replay the closed world tables; ensure aliases and stale score bits cannot inflate them."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import world_groups as w  # noqa: E402


def pairs():
    return [
        w.r.bound.rows(
            w.r.bound.checked_file(
                w.HERE / "reports" / f"comparison_{arm}" / "LITERAL_PAIRS.jsonl", pin
            )
        )
        for arm, pin in w.PINS.items()
    ]


class WorldGroupTests(unittest.TestCase):
    def test_population_and_closed_counts(self):
        report = w.count(*pairs())
        self.assertEqual(report["groups_by_split"], {"test": 12, "ood": 4})
        for route, table in report["routes"].items():
            for metric, denominator in (
                ("affected_both", 16),
                ("unaffected_both", 16),
                ("affected_rows", 32),
                ("unaffected_rows", 32),
                ("absent_rows", 16),
                ("unrelated_rows", 16),
                ("answerable_exact", 64),
                ("abstain_target_exact", 32),
                ("all_six_distinct", 16),
            ):
                self.assertEqual(table[metric]["of"], denominator)
            expected = (4, 11, 6) if route == "latent" else (13, 14, 14)
            self.assertEqual(tuple(table["affected_both"][s] for s in w.SOURCES), expected)

    def test_alias_not_an_extra_response_and_missing_endpoint_rejected(self):
        a, b = pairs()
        for arr in (a, b):
            row = next(x for x in arr if x["context"].get("mode") == "absent")
            row["context"]["aliases"] = []
        with self.assertRaisesRegex(ValueError, "aliases"):
            w.count(a, b)
        a, b = pairs()
        a.remove(next(x for x in a if x["context"].get("mode") == "affected"))
        with self.assertRaisesRegex(ValueError, "incomplete"):
            w.count(a, b)

    def test_normalized_score_replayed_not_trusted(self):
        a, b = pairs()
        row = next(x for x in b if x["panel"] == "worlds.jsonl")
        row["trained"]["exact_match"] = not row["trained"]["exact_match"]
        with self.assertRaisesRegex(ValueError, "exact-match drift"):
            w.count(a, b)


if __name__ == "__main__":
    unittest.main()
