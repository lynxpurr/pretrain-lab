"""Tiny counterexamples for the d1 copy review. No corpus or model access."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from recompute import change, join, marks, pair_summary, recurrence

CASE = dict(task="instruction", variant="copy", case_id="i", pool="new", source_id="n",
            name="Ana", number=17, source="Ana packed 17 bags.")


def score(answer, stop="eos"):
    return marks(CASE, dict(answer=answer, stop=stop))


class Guards(unittest.TestCase):
    def test_boundaries(self):
        self.assertEqual(score("  " + CASE["source"] + " ", "im_end")["exact"], 1)
        self.assertEqual(score(CASE["source"], "length")["exact"], 0)
        self.assertEqual(score("Ana17")["name"], 1)
        self.assertEqual(score("Ana17")["word"], 0)
        self.assertEqual(score("Ana有17件。")["word"], 1)
        self.assertEqual(score("ana 117")["name"], 0)
        self.assertEqual(score("ana 117")["number"], 0)
        self.assertEqual(score("17", "length")["short_loss"], 0)
        self.assertEqual(score("17")["short_loss"], 1)

    def test_join(self):
        r = dict(case_id="i", answer="17", stop="eos", marks=score("17"))
        self.assertEqual(len(join([CASE], [r])), 1)
        for cases, raw in (([CASE], [dict(r, case_id="j")]), ([CASE], []),
                           ([CASE, CASE], [r, r]), ([CASE], [dict(r, answer="Ana")])):
            with self.assertRaises(ValueError):
                join(cases, raw)

    def test_disjoint(self):
        a, b, c = score(CASE["source"]), score("17"), score("Ana")
        pairs = [change(a, b, c), change(c, b, b), change(a, a, b), change(c, a, b)]
        row = pair_summary(pairs)
        self.assertEqual([row[k] for k in ("both", "gain", "loss", "neither")], [1] * 4)
        self.assertEqual(row["exact_to_missing"], 1)
        self.assertEqual(row["inexact_to_missing"], 1)
        self.assertEqual(row["exact_to_missing_also_translation"], 0)
        self.assertEqual(row["missing_also_translation"], 1)
        self.assertEqual(row["delta_name"], -2)
        self.assertEqual(row["delta_exact"], 0)

    def test_repeated_sources(self):
        a = dict(unit="i", s0_exact=2, name_loss=3, exact_to_missing=2)
        result = recurrence("new", [a, dict(a, exact_to_missing=1)])
        self.assertEqual([r["affected"] for r in result[3:6]], [2, 1, 0])
        self.assertEqual(result[3]["affected_units"], 1)
        self.assertTrue(all(r["affected"] == "NA" for r in result[6:]))


if __name__ == "__main__":
    unittest.main()
