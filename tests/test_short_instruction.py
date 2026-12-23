"""CPU-only controls for d1. No private weights, tokenizer or prior runs required."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from short_instruction_cases import HEADERS, notices
from short_instruction_run import reuse
from short_instruction_score import controls, marks, notice_controls
from short_instruction_report import adjudicate, compare, screen, summarize, supplement


def fixture():
    return [dict(source="Alma packed 31 suitcases.", reference="Alma打包了31个行李箱。", name="Alma",
                 number=31, task="instruction", variant=v, case_id="sample-"+v) for v in HEADERS]


class InstructionTests(unittest.TestCase):
    def test_all_notice_controls(self):
        cases = list(notices())
        self.assertEqual(len(cases),48)
        self.assertEqual(controls(cases), 48*8)
        self.assertEqual(len({r["event"] for r in cases}),24)
        for r in cases:
            for name, answer, stop, _ in notice_controls(r):
                scores=marks(r,answer,stop)
                if name == "fake_tip":
                    self.assertEqual(scores["tip"],0)
                    fixed = supplement(scores,answer)
                    self.assertEqual(fixed["instruction_v2"],1)
                    self.assertEqual(fixed["instruction"],scores["instruction"])
                    self.assertEqual(fixed["rule_pass_v2"],0)
                if name == "invented":
                    self.assertEqual(scores["invented"],1)

    def test_exact_and_fragment(self):
        self.assertEqual(controls(fixture()),40)
        r=fixture()[3]
        for answer in ["31","31 suitcases", "31 suitcases."]:
            result=marks(r,answer,"im_end")
            self.assertFalse(result["name"] or result["echo"] or result["zh"] or result["exact"])
            self.assertTrue(result["short_loss"])
        self.assertTrue(marks(r,"31 suitcases","im_end")["tail"])
        self.assertFalse(marks(r,"131 suitcases","im_end")["number"])
        self.assertTrue(marks(r,r["source"],"im_end")["echo"])
        self.assertFalse(marks(r,r["source"],"im_end")["zh"])
        self.assertTrue(marks(r,r["reference"],"eos")["zh"])
        self.assertFalse(marks(r,"31","length")["short_loss"])

    def test_screen_includes_role_errors_and_hides_model(self):
        r=next(notices())
        _,answer,stop,_=next(c for c in notice_controls(r) if c[0]=="reversed")
        row=dict(**r,answer=answer,stop=stop,marks=marks(r,answer,stop))
        data={"A":[row],"S2_42":[row.copy()]}
        entries=screen(data)
        self.assertEqual(len(entries),1)
        self.assertEqual(set(entries[0]),{"uid","answer","question"})
        with TemporaryDirectory() as tmp:
            f=Path(tmp)/"labels.csv"
            f.write_text("uid,judgment,reason\n")
            with self.assertRaises(ValueError):
                adjudicate(data,f)
            with f.open("a") as h:
                print(entries[0]["uid"]+",swap,dates reversed",file=h)
            self.assertEqual(len(adjudicate(data,f)),2)
            self.assertFalse(row["marks"]["review_pass"])

    def test_reuse_requires_same_instruction(self):
        r=dict(**fixture()[3],pool="k1",prior_id="original",messages=[dict(role="user",content="translate")])
        old=dict(**r,answer="31",stop="im_end",answer_tokens=1,prompt_tokens=8)
        prior={"k1":{"original":old}}
        self.assertEqual(reuse(r,prior)["answer"],"31")
        with self.assertRaises(ValueError):
            reuse({**r,"messages":[dict(role="user",content="copy")]},prior)

    def test_switch_and_paired_units(self):
        data=[]
        for pool in ("guards","k1","new"):
            for i in range(4):
                for r in fixture():
                    ans={"copy":r["source"],"translate":r["reference"],"translate_zh":r["reference"],
                         "name":r["name"],"number":"31"}[r["variant"]]
                    data.append(dict(**r,pool=pool,unit="same",source_id=str(i),negative=i>1,timed=i%2,
                                     marks=marks(r,ans,"im_end")))
        counts, effects=summarize({"S0_42":data,"S2_42":data})
        row=next(x for x in counts if x["metric"]=="switch")
        self.assertEqual((row["clusters"],row["count"]),(1,4))
        self.assertTrue(all(r["delta"]==0 for r in effects if r["metric"]=="exact"))
        with self.assertRaises(ValueError):
            compare({"a":{"1":None},"b":{"2":None}},"changed","zh","a","b",[])


if __name__=="__main__":
    unittest.main()
