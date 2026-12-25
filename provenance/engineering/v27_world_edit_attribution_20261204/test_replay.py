import unittest

import replay as r


def cells(own0, own1, old, new):
    def row(gold, a, b):
        return dict(
            context={"target": gold},
            base={"text": a, "exact_match": r.wg.norm(a) == gold},
            trained={"text": b, "exact_match": r.wg.norm(b) == gold},
        )

    return {s: row(g, old[s], new[s]) for s, g in enumerate((own0, own1))}


class Attribution(unittest.TestCase):
    def test_names_and_numeric_boundaries(self):
        self.assertTrue(r.contains("The place: (NAbcdefghi).", "nabcdefghi"))
        self.assertFalse(r.contains("αNabcdefghi or Nabcdefghij", "nabcdefghi"))
        self.assertTrue(r.contains("Quantity: (21).", "21"))
        for s in ("21.5", ".21", "121", "21kg", "-21", "−21", "3,021", "21,000", "+21"):
            self.assertFalse(r.contains(s, "21"), s)

    def test_exhaustive_missed_text_categories(self):
        own, twin = "nabcdefghi", "nzzzzzzzzz"
        for text, category in zip(
            (
                "At Nabcdefghi.",
                "Nabcdefghi or Nzzzzzzzzz",
                "Nzzzzzzzzz",
                "NOT specified.",
                "Elsewhere.",
            ),
            r.CLASSES,
            strict=True,
        ):
            self.assertEqual(r.nonexact(text, own, twin), category)
        with self.assertRaises(ValueError):
            r.nonexact("Nabcdefghi.", own, twin)

    def test_group_direction_and_both_wrong_exchange(self):
        g = cells("21", "24", ["About 21.", "Not specified."], ["21", "24"])
        loss = cells("21", "24", ["21", "24"], ["21", "21"])
        swap = cells("21", "24", ["21", "21"], ["24", "24"])
        s = r.analyze({"g": g, "loss": loss, "swap": swap})
        self.assertEqual(
            s["row_transitions"], {"both_correct": 1, "gain": 3, "loss": 2, "both_incorrect": 0}
        )
        self.assertEqual(s["missed_endpoints_among_group_transitions"]["gain"]["mixed"], 1)
        self.assertEqual(s["missed_endpoints_among_group_transitions"]["loss"]["all_absent"], 1)
        self.assertEqual(s["both_sides_correct_transitions"]["both_incorrect"], 1)
        with self.assertRaises(ValueError):
            r.analyze({"orphan": {0: g[0]}})

    def test_live_pinned_census(self):
        all_routes = r.replay()["routes"]
        for arms in all_routes.values():
            for s in arms.values():
                self.assertEqual((s["groups"], s["rows"]), (16, 32))
                self.assertEqual(s["rows_by_target_type"], {"nonce_name": 28, "integer": 4})
                for d in ("gain", "loss"):
                    self.assertEqual(
                        sum(s["missed_text_among_row_transitions"][d].values()),
                        s["row_transitions"][d],
                    )
                    self.assertEqual(
                        sum(s["missed_endpoints_among_group_transitions"][d].values()),
                        s["both_sides_correct_transitions"][d],
                    )
        self.assertEqual(all_routes["latent"]["A"]["row_transitions"]["gain"], 12)


if __name__ == "__main__":
    unittest.main()
