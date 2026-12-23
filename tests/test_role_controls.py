"""D4 invariants with synthetic records only, no GPU or owner data."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from role_controls import (DATES, FIELDS, ROLES, actionable, check_values, controls, expand,
                           group_by_table, opposite, reference_forms, score)

FIXTURES = {
    "names": {"A":{"value":"Albert"},"B":{"value":"Gordon"}},
    "codes": {"A":{"value":"012345"},"B":{"value":"543210"}},
    "event": {"A":dict(day="20",deadline="11",capacity="36"),
              "B":dict(day="25",deadline="15",capacity="42")},
}


class Controls(unittest.TestCase):
    def test_permutations(self):
        for task,source in FIXTURES.items():
            rows=list(expand(task,0,source))
            tables=group_by_table(rows)
            self.assertEqual(len(tables),16 if task=="event" else 8)
            self.assertEqual(len({r["messages"][0]["content"] for r in rows}),len(rows))
            for part in tables.values():
                for r in part:
                    role=r["role"]
                    f=r["field"]
                    toggled = False if f=="capacity" else r["swaps"][int(f=="deadline")]=="1"
                    self.assertEqual(r["value"],source[opposite(role) if toggled else role][f])
                    self.assertEqual(r["position"],int(role=="B") ^ r["reverse"])
                    self.assertEqual(r["messages"][0]["content"].index(r["value"]) <
                                     r["messages"][0]["content"].index(r["bindings"][opposite(role)][f]),
                                     r["position"]==0)

    def test_shortcuts(self):
        rows=[r for k,v in FIXTURES.items() for r in expand(k,0,v)]
        tests=controls(rows)
        self.assertEqual(len(tests),27)
        for x in tests:
            if x["rule"]=="gold":
                self.assertEqual(x["tables"],x["all_correct"])
            elif x["rule"] in ("first","last") and x["task"]!="event":
                self.assertEqual((x["strict"],x["all_correct"]),(x["tables"],0))
            else:
                self.assertEqual(x["all_correct"],0)

    def test_date_and_units(self):
        for r in expand("event",0,FIXTURES["event"]):
            val, field, role=r["value"],r["field"],r["role"]
            for kind,forms in reference_forms(r).items():
                for text in forms:
                    m=score(r,text,"eos")
                    self.assertEqual(m["verdict"],kind)
                    self.assertEqual(m["clear"],kind!="extract")
                    self.assertEqual(m["strict"],0)
            if field in DATES:
                other=DATES[1-DATES.index(field)]
                self.assertEqual(score(r,r["bindings"][role][other],"im_end")["swapped_date"],1)
                self.assertEqual(score(r,r["bindings"][opposite(role)][other],"im_end")["verdict"],"both_wrong")
                wrong=[f"9月{val}日",f"July {val}",val+"人",
                       ("报名截止日=" if field=="day" else "举办日=")+val,
                       ("registration deadline=" if field=="day" else "event day=")+val]
            else:
                wrong=[f"8月{val}日",val+" kg",val+" locations"]
            for text in [*wrong,val+"0",val+"，免费入场",val+" at the library",val+" "+val,
                         r["messages"][0]["content"].rsplit("\n",1)[0]]:
                self.assertFalse(score(r,text,"eos")["clear"])
            self.assertFalse(score(r,val,"length")["clear"])
            self.assertEqual(score(r,r["bindings"][opposite(role)][field],"im_end")["verdict"],"other_role")
            self.assertEqual(score(r," "+val+"\n","im_end")["strict"],1)

    def test_bad_calendar(self):
        for key,value in [("day","32"),("deadline","22"),("deadline","08"),("day","25"),("capacity","21")]:
            bad=deepcopy(FIXTURES["event"])
            bad["A"][key]=value
            with self.assertRaises(ValueError):
                check_values(bad)
        with self.assertRaises(ValueError):
            check_values({"A":{"value":"Albert"},"B":{"value":"123456"}})

    def test_duplicate_and_stale(self):
        rows=list(expand("codes",0,FIXTURES["codes"]))
        for broken in ([*rows,rows[0]],rows[1:], [rows[1],rows[0],*rows[2:]],
                       [dict(rows[0],value="000000"),*rows[1:]]):
            with self.assertRaises(ValueError):
                group_by_table(broken)
        self.assertFalse(score(rows[0],"12345","im_end")["strict"])
        with self.assertRaises(ValueError):
            score(rows[0],"012345","bad")

    def test_preparation(self):
        for text in ["请提前确认出行路线。","带好笔记本","Please check your route in advance.","Bring a notebook."]:
            self.assertTrue(actionable(text))
        for text in ["请加一条具体的准备建议。","做好准备","Include one practical preparation tip.",
                     "Please prepare.", "带好笔记本，否则罚款。", "Bring a notebook. Free admission."]:
            self.assertFalse(actionable(text))


if __name__=="__main__":
    unittest.main()
