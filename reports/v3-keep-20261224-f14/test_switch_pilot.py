"""Negative controls for F14. No model or local training files are required."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from copy_pilot import BASELINES, ORDERS, build as previous
from switch_cases import build, check, split_source
from switch_score import controls, gate, grade, swapped, triples
from switch_report import contrasts, join, summarize

SOURCES = list(previous())
ROWS = list(build(SOURCES))


def scored(ok):
    return [dict(r, gap=0, marks=grade(r, r["targets"][r["request"]] if ok(r) else "", "im_end"))
            for r in ROWS]


class SwitchTests(unittest.TestCase):
    def test_boundaries(self):
        check(ROWS)
        self.assertEqual(len(ROWS), 384)
        self.assertEqual(split_source(SOURCES[0]), dict(
            name="Lucy will arrive", number="in 17 minutes", full="Lucy will arrive | in 17 minutes"))
        self.assertEqual(split_source(SOURCES[4])["full"], "In 17 minutes | Lucy will arrive")
        self.assertTrue(any("-minute" in r["targets"]["number"] for r in ROWS))
        for text in ("Lucy will arrive | in 17 minutes.", "Lucy will arrive in 28 minutes.",
                     "Lucy will arrive in 17 minutes", "Lucy will arrive in 17 or 28 minutes."):
            with self.assertRaises(ValueError):
                split_source(dict(SOURCES[0], source=text))
        for rows in (ROWS[:-1], ROWS[::-1], [ROWS[0], *ROWS]):
            with self.assertRaises(ValueError):
                check(rows)

    def test_termination_and_choice(self):
        full, name, number = ROWS[:3]
        line = full["targets"]["full"]
        self.assertEqual(grade(full, line+" ", "eos")["exact"], 1)
        self.assertEqual(grade(full, line, "length")["exact"], 0)
        self.assertEqual(grade(name, line, "eos")["label"], "full")
        self.assertEqual(grade(number, "Lucy will arrive", "im_end")["label"], "name")
        self.assertEqual(grade(name, "Lucy", "im_end")["label"], "bare_name")
        self.assertEqual(grade(number, "17", "im_end")["label"], "bare_number")
        self.assertEqual(grade(number, "in 17 minutes.", "eos")["extra"], 1)
        self.assertEqual(grade(full, "LucyX 117", "eos")["name_present"], 0)
        self.assertEqual(grade(full, "LucyX 117", "eos")["number_present"], 0)
        with self.assertRaises(ValueError):
            grade(full, line, "unknown")

    def test_fixed_position_cannot_pass_swaps(self):
        results = {r["mode"]:r for r in controls(ROWS)}
        self.assertEqual(results["gold"]["six"], 64)
        self.assertEqual(results["fixed_name_left"]["triple"], 64)
        self.assertEqual(results["fixed_name_right"]["triple"], 64)
        self.assertFalse(any(v["six"] for k,v in results.items() if k != "gold"))
        self.assertEqual(results["opposite"]["full"], 128)
        self.assertEqual(results["opposite"]["both"], 0)

    def test_join_and_invalid_grades(self):
        r = ROWS[0]
        pos = dict(case_id=r["case_id"], prompt_tokens=36, gap=1)
        answer = r["targets"]["full"]
        a = dict(case_id=r["case_id"], prompt_tokens=36, answer_tokens=8, answer=answer,
                 marks=grade(r, answer, "im_end"), stop="im_end")
        self.assertEqual(join([r], [pos], [a])[0]["marks"]["exact"], 1)
        for attrs in (dict(case_id="wrong"), dict(answer="17"), dict(stop="length"),
                      dict(answer_tokens=64), dict(prompt_tokens=37)):
            with self.assertRaises(ValueError):
                join([r], [pos], [dict(a, **attrs)])
        with self.assertRaises(ValueError):
            join([r], [pos], [])

    def test_reject_mixed_or_missing_groups(self):
        ok = scored(lambda _:True)
        for rows in (ok[:-1], ok+[ok[0]], [dict(ok[0], family="bad"), *ok[1:]]):
            with self.assertRaises(ValueError):
                triples(rows)
        complete = triples(ok)
        for rows in (complete[:-1], complete + [complete[0]]):
            with self.assertRaises(ValueError):
                swapped(rows)

    def test_gate_counts_contexts_not_variants(self):
        all_ok = triples(scored(lambda _:True))
        none = triples(scored(lambda _:False))
        one = triples(scored(lambda r:r["family"] == "arrival"))
        two = triples(scored(lambda r:r["family"] in ("arrival","sleep")))
        left = triples(scored(lambda r:r["order"] == ORDERS[0]))
        arms = {a:all_ok for a in BASELINES}
        arms["A"] = none
        self.assertEqual(gate(arms)["decision"], "review")
        for part in (none, one, left):
            arms["S0_44"] = part
            self.assertEqual(gate(arms)["failed_s0"], ["S0_44"])
        arms["S0_44"] = two
        self.assertEqual(gate(arms)["failed_s0"], [])
        del arms["S0_43"]
        with self.assertRaises(ValueError):
            gate(arms)

    def test_joint_upper_bound_and_clustered_contrasts(self):
        data = scored(lambda r:r["request"] != "name")
        tr = [dict(t, old_full=1, old_full_both=0, gap=0) for t in triples(data)]
        total, confusion = summarize("fake",data,tr,{"arrival"})
        self.assertEqual(total[0]["triple"], 0)
        self.assertEqual(total[0]["all_ended"], 128)
        self.assertEqual(total[-1]["n"], 120)
        self.assertEqual(confusion[1]["other"], 128)
        diff = contrasts("fake", tr)[0]
        self.assertEqual((diff["delta"],diff["low"],diff["high"]), (128,128,128))


if __name__ == "__main__":
    unittest.main()
