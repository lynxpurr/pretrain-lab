"""D4 score replay, stopping rules and bidirectional controls on synthetic records."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from role_controls import DATES, ROLES, expand, opposite, score
from role_report import BASELINES, coverage, decision, literal_bounds, pair_stats, scored, transitions

CODES={"A":{"value":"234019"},"B":{"value":"501231"}}
EVENT={"A":dict(day="20",deadline="12",capacity="36"),"B":dict(day="25",deadline="15",capacity="42")}


def fixture(task="codes", rule="oracle"):
    cases=list(expand(task,0,EVENT if task=="event" else CODES))
    results,positions=[],[]
    for r in cases:
        literal=task!=r["task"]
        text=r["value"]
        losses={} if literal else dict(target=1.,other=2.)
        if r["field"] in DATES:
            losses["date"]=2.
        if not literal:
            if rule=="first":
                text=r["bindings"][ROLES[r["reverse"]]][r["field"]]
                if r["position"]:
                    losses.update(target=3.)
            if rule=="inverse":
                text=r["bindings"][opposite(r["role"])][r["field"]]
                losses.update(target=3.)
            if rule=="tie":
                losses.update(other=1.)
        results.append(dict(case_id=r["case_id"],answer=text,prompt_tokens=33,answer_tokens=3,
                            stop="im_end",nll=losses,marks=score(r,text,"im_end")))
        positions.append(dict(case_id=r["case_id"],tokens=33))
    return cases,results,positions


class ReportTests(unittest.TestCase):
    def test_literal_diagnostic_never_changes_marks(self):
        rows=scored(*fixture())
        source=[dict(r,answer="234019 | 501231",strict=0,clear=0) for r in rows if r["task"]=="codes"]
        for m in literal_bounds(source):
            self.assertEqual(m["n"],m["target_present"])
            self.assertEqual(m["tables"],m["all_present"])
            self.assertEqual((m["all_solo"],m["no_competing_value"]),(0,0))
        for m in literal_bounds(rows):
            self.assertEqual((m["all_present"],m["all_solo"]),(m["tables"],m["tables"]))
        self.assertTrue(all(not r["strict"] and not r["clear"] for r in source))
        cuts=[dict(r,answer=r["value"][:2],ended=0) for r in source]
        for m in literal_bounds(cuts):
            self.assertEqual((m["cut_possible_prefix"],m["target_present"]),(m["n"],0))

    def test_pairing(self):
        for rule,column in [("oracle","preferred"),("first","same_preference"),
                            ("inverse","inverse_preference"),("tie","preference_ties")]:
            rows=scored(*fixture(rule=rule))
            for m in pair_stats(rows):
                self.assertEqual(m[column],m["n"])
                if rule=="first":
                    self.assertEqual(m["strict"],0)
                    self.assertEqual(m["first"],m["n"])
                    self.assertEqual(m["preferred_items"],m["n"])
                if rule=="tie":
                    self.assertEqual(m["preferred"],0)

    def test_interventions(self):
        for task in ("event","codes"):
            rows=scored(*fixture(task))
            for row in transitions(rows):
                self.assertEqual(row["changed_output"],row["target_changes"]*row["n"])
                self.assertEqual(row["both_strict"],row["n"])
            for row in coverage(rows):
                self.assertEqual(row["strict"],row["n"])
        fixed=list(transitions(scored(*fixture(rule="first"))))
        for x in fixed:
            if x["axis"]=="order":
                self.assertEqual(x["n"],x["changed_output"])
        for x in pair_stats(scored(*fixture("event"))):
            if x["field"]=="day_vs_deadline":
                self.assertEqual(x["preferred"],x["n"])

    def test_integrity(self):
        cases,answers,pos=fixture()
        for changes in (dict(case_id="stale"),dict(stop="length"),dict(answer="edited"),
                        dict(prompt_tokens=32),dict(nll={"target":float("nan"),"other":2.0})):
            with self.assertRaises(ValueError):
                scored(cases,[dict(answers[0],**changes),*answers[1:]],pos)
        with self.assertRaises(ValueError):
            scored(cases,answers[:-1],pos)

    def test_all_seeds_required(self):
        groups=[dict(arm=a,task=t,lang=lang,level=level,strict=int(a!="S0_44"))
                for t in ("names","codes","event") for a in BASELINES for lang in ("zh","en")
                for level in ("table","activity")]
        self.assertTrue(all(d["next_step"]=="stop expansion" for d in decision(groups).values()))
        with self.assertRaises(ValueError):
            decision(groups[:-1])
        for g in groups:
            g["strict"]=1
        self.assertTrue(all(d["next_step"]=="check robustness" for d in decision(groups).values()))


if __name__=="__main__":
    unittest.main()
