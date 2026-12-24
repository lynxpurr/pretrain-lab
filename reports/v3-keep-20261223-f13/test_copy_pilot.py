"""F13 scoring, grouping and stop conditions on synthetic outputs only."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from copy_audit import frame, frame_matcher
from copy_pilot import (BASELINES, CANDIDATES, ORDERS, build, controls, gate, group_scores,
                        score, validate)
from copy_results import contrasts, interval, join, regressions, summarize

CASES = list(build())


def fixture(valid):
    return [dict(r, marks=score(r, r["source"] if valid(r) else r["number"], "im_end"))
            for r in CASES]


class PilotTests(unittest.TestCase):
    def test_controls(self):
        tests = {r["control"]:r for r in controls(CASES)}
        self.assertEqual(tests["truth"]["full"], 32)
        self.assertEqual(tests["truncated"]["finished"], 0)
        self.assertEqual(tests["fixed"]["exact"], 32)
        self.assertEqual(tests["tail"]["name"], 64)
        self.assertEqual(tests["prompt"]["name"], 128)
        self.assertEqual(tests["prompt"]["exact"], 0)
        self.assertEqual(tests["extra"]["continued"], 128)
        self.assertEqual(tests["wrong_name"]["name"], 0)
        self.assertEqual(tests["wrong_number"]["number"], 0)

    def test_boundaries(self):
        r = CASES[0]
        self.assertEqual(score(r, " \n" + r["source"], "eos")["exact"], 1)
        near = score(r, r["name"]+"x 0"+r["number"], "im_end")
        self.assertEqual((near["name"], near["number"], near["substring"]), (0, 0, 1))
        with self.assertRaises(ValueError):
            score(r, "", "stop")
        match = frame_matcher([frame(r)])
        self.assertTrue(match.search("Another passenger wrote: Bea will arrive in 19 minutes."))
        self.assertFalse(match.search("Bea will arrive in 19 days."))

    def test_pairs(self):
        # Only one name works. It must not score on name changes.
        rows = fixture(lambda r: r["name_index"] == 0)
        g = summarize({"model": group_scores(rows)})[0]
        self.assertEqual((g["full"], g["name_pairs"], g["number_pairs"]), (0, 0, 32))
        rows = fixture(lambda r: r["number_index"] == 0)
        g = summarize({"model": group_scores(rows)})[0]
        self.assertEqual((g["full"], g["name_pairs"], g["number_pairs"]), (0, 32, 0))
        for bad in (rows[:-1], [rows[0]]+rows):
            with self.assertRaises(ValueError):
                group_scores(bad)

    def test_stop_by_family(self):
        perfect = group_scores(fixture(lambda r: True))
        no = group_scores(fixture(lambda r: False))
        one = group_scores(fixture(lambda r: r["family"] == "arrival"))
        two = group_scores(fixture(lambda r: r["family"] in ("arrival","sleep") and
                                   r["order"] == ORDERS[0]))
        groups = {a:perfect for a in BASELINES}
        groups["A"] = no
        self.assertEqual(gate(groups)["decision"], "eligible_for_review")
        groups["S0_43"] = one
        self.assertEqual(gate(groups)["failed_s0"], ["S0_43"])
        groups["S0_43"] = two
        self.assertEqual(gate(groups)["failed_s0"], [])
        groups["S0_44"] = no
        self.assertEqual(gate(groups)["decision"], "stop")
        del groups["A"]
        with self.assertRaises(ValueError):
            gate(groups)

    def test_join(self):
        for rows in (CASES[:-1], list(reversed(CASES)), [*CASES, CASES[0]]):
            with self.assertRaises(ValueError):
                validate(rows)
        r = CASES[0]
        g = dict(case_id=r["case_id"], prompt_tokens=31)
        a = dict(**g, answer=r["source"], stop="eos", answer_tokens=10,
                 marks=score(r, r["source"], "eos"))
        self.assertEqual(len(join([r], [g], [a])), 1)
        for kw in (dict(stop="length"), dict(answer_tokens=64), dict(case_id="?"),
                   dict(prompt_tokens=32), dict(answer="false")):
            with self.assertRaises(ValueError):
                join([r], [g], [dict(a, **kw)])
        with self.assertRaises(ValueError):
            join([r], [g], [])

    def test_cluster_contrasts_and_turnovers(self):
        left = fixture(lambda r: r["order"] == ORDERS[1])
        all_ok = fixture(lambda r: True)
        result = contrasts({"A":group_scores(left)})[0]
        self.assertEqual((result["low"], result["high"], result["omit_min"]), (16, 16, 15))
        arms = {a:all_ok for a in BASELINES}
        arms.update({a:left for a in CANDIDATES})
        paired, repeat = regressions(arms)
        self.assertEqual(paired[0]["lost"], 64)
        self.assertEqual(paired[0]["affected_families"], 16)
        self.assertEqual(sum(r["drop_seeds"] == 3 for r in repeat), 64)
        delta = interval(np.array([-1,1]), np.array([[0,1],[1,0]]))
        self.assertEqual((delta["delta"], delta["low"], delta["high"]), (0, 0, 0))
        arms[CANDIDATES[0]] = list(reversed(left))
        with self.assertRaises(ValueError):
            regressions(arms)


if __name__ == "__main__":
    unittest.main()
