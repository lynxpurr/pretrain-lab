"""CPU checks for the V3 paired diagnostics. No weight or private data dependencies."""
from copy import deepcopy
from pathlib import Path
import random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from short_cross import make_record, render
from short_cross_report import paired_counts
from short_keep import generate, score
from short_keep_report import candidate, ballots, preferences
from short_paired_cases import crossed, translations, variants
from short_retention_probe import decode


class PairedTests(unittest.TestCase):
    @staticmethod
    def record(pos="middle"):
        return make_record(random.Random(43), 0, 6, pos, "P1", "d6", set(), set())

    def test_only_query_changes(self):
        for lang in ("zh", "en"):
            for row in render(self.record(), lang)[2:]:
                before = deepcopy(row)
                original, new_q, new_h, both = variants(row)
                self.assertEqual(row, before)
                self.assertTrue(original["original"])
                self.assertFalse(any(r["original"] for r in (new_q, new_h, both)))
                self.assertEqual(original["messages"][:2], new_q["messages"][:2])
                self.assertEqual(new_h["messages"][:2], both["messages"][:2])
                self.assertNotEqual(original["messages"][-1], new_q["messages"][-1])
                for r in (original, new_q, new_h, both):
                    self.assertEqual(row["source"], r["source"])
                    self.assertEqual(row["expected"], r["expected"])

    def test_nested_lookup(self):
        for pos in ("first", "middle", "last"):
            for lang in ("en", "zh"):
                row = render(self.record(pos), lang)[1]
                cells = list(variants(row))
                self.assertEqual([r["k"] for r in cells], [3,4,6] if pos == "middle" else [2,3,4,6])
                self.assertTrue(cells[-1]["original"])
                for r in cells:
                    self.assertEqual(list(r["source"])[r["slot"]], row["target"])
                    self.assertEqual(r["source"][row["target"]], row["expected"])
                    self.assertEqual(len(r["source"]), r["k"])

    def test_complete_design_and_rejection(self):
        from short_cross import cells
        rng, values, rows = random.Random(42), set(), []
        for i, cell in enumerate(cells("full") * 3):
            rec = make_record(rng, i, *cell, values, set())
            for lang in ("en", "zh"):
                rows.extend(render(rec, lang))
        design = crossed(rows)
        self.assertEqual(len(design), 2376)
        self.assertEqual(len({r["case_id"] for r in design}), 2376)
        self.assertEqual(sum(r["original"] for r in design), 600)
        rows[2]["expected"] = "bad"
        with self.assertRaises(AssertionError):
            crossed(rows)

    def test_candidate_does_not_require_tip_keyword(self):
        row = generate()[1]
        answer = "Woodworking class on October 5 has 21 places. Wear gloves."
        def mark(answer, stop="im_end"):
            return {**row, "answer":answer, "stop":stop, **score(row, answer, stop)}
        case = mark(answer)
        self.assertFalse(case["item_pass"])
        self.assertTrue(candidate(case))
        self.assertFalse(candidate(mark(answer, "length")))
        self.assertFalse(candidate(mark(answer.replace("21", "27"))))
        self.assertFalse(candidate(mark(answer.replace("gloves", "3 gloves"))))
        sheet = ballots({("S0",128): [case], ("S2",128): [case]})
        self.assertEqual(len(sheet), 1)
        self.assertEqual(set(sheet[0]), {"uid", "question", "answer"})

    def test_counterfactual_prefers_both_or_neither(self):
        cases = translations()
        self.assertEqual(len(cases), 96)
        self.assertTrue(all("tomorrow" not in r["source"] and "明天" not in r["source"] for r in cases))
        for oracle, correct in ((False,0), (True,48)):
            rows = []
            for r in cases:
                ok = oracle or r["side"] == 0
                rows.append(dict(**r, loss=1 if ok else 2, foil_loss=2 if ok else 1))
            pairs = list(preferences(rows))
            self.assertEqual(len(pairs), 48)
            self.assertEqual(sum(p["item_both"] for p in pairs), correct)
            self.assertEqual(sum(p["item_hits"] for p in pairs), 48+correct)
        rows[0]["foil"] = rows[0]["reference"]
        with self.assertRaises(AssertionError):
            list(preferences(rows))

    def test_stops_and_clustered_bootstrap(self):
        class Tok:
            def decode(self, ids, skip_special_tokens):
                return str(ids)
        self.assertEqual(decode(Tok(), [1,2,3,0]), dict(answer="[1]", answer_tokens=1, stop="im_end"))
        self.assertEqual(decode(Tok(), [0])["stop"], "eos")
        self.assertEqual(decode(Tok(), [5])["stop"], "length")
        zero = paired_counts([1,0]*3, [0,1]*3, [1,1,2,2,3,3])
        self.assertEqual((zero["units"], zero["low"], zero["high"]), (3,0,0))
        fixed = paired_counts([1,1,1], [0,0,0], [1,1,2])
        self.assertEqual((fixed["gain"], fixed["low"], fixed["high"]), (3,3,3))
        with self.assertRaises(ValueError):
            paired_counts([1], [0,0], [1,2])


if __name__ == "__main__":
    unittest.main()
