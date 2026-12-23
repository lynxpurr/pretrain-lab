"""T4 CPU controls. Only fabricated roles and feature records, no corpus or weights."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from sft_support import COLUMNS_OUT, MAIN, Row, check_totals, joint, key, overlap, target_support
from sft_support_rows import band, base_intervals, family, history_kind, language, query_kind
from sft_support_literal import visible


def example(source="base", **kw):
    row=Row(source,"copy","zh","single","digits","6","3","201",band(201),"4",
            "full","template","prefix","short","1","0","none")
    return row._replace(**kw)


class CoverageTests(unittest.TestCase):
    def test_prior_user_values_are_exact(self):
        self.assertTrue(visible("0123",["甲=0123，乙=9876。","查询甲。"]))
        self.assertFalse(visible("123",["甲=0123"]))
        self.assertFalse(visible("0123",["0, 1, 2, 3"]))
        self.assertFalse(visible("0123",["no value","code=X0123"]))
        self.assertFalse(visible("Key",["key=1589"]))
        self.assertFalse(visible("12",["first 1","2 later"]))

    def test_empty_cut_bucket(self):
        counts=dict(short=2,short_labels=6,long=0,long_labels=0)
        ref=dict(partial=0,short_turns=2,short=6,end_labels=2,labels=6)
        check_totals(counts,{},ref)
        with self.assertRaises(ValueError):
            check_totals(counts,{},dict(ref,partial=1))
        with self.assertRaises(ValueError):
            check_totals(counts,dict(cut_labels=5),ref)
        check_totals(counts,dict(cut=1,cut_labels=5),dict(ref,partial=1,labels=11))

    def test_real_boundary_semantics(self):
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"bounds.csv"
            x=np.ones((3,8),dtype=np.uint16)
            x[1,6:]=0
            def intervals(text):
                p.write_text("block,start,stop\n"+text)
                return list(base_intervals(p,x))
            self.assertEqual(intervals("1,0,3\n1,3,6\n2,0,8\n"),[(1,0,3),(1,3,6),(2,0,8)])
            for invalid in ("1,0,3\n2,0,8\n","0,0,8\n","1,0,4\n1,3,6\n","1,0,6\n"):
                with self.assertRaises(ValueError):
                    intervals(invalid)
        self.assertEqual(history_kind(["user","assistant"],1),"single")
        roles=["system","user","assistant","user","assistant"]
        self.assertEqual(history_kind(roles,2),"first")
        self.assertEqual(history_kind(roles,4),"later")
        self.assertEqual(history_kind(["user","assistant","tool","assistant"],3),"tool")

    def test_prompt_classification(self):
        self.assertEqual(language("复制编号 Q2W5"),"zh")
        self.assertEqual(language("Copy reference K5T4"),"en")
        self.assertEqual(language("Alpha 对应什么？"),"mixed")
        self.assertEqual(query_kind("Copy 12 times 8.",[],"single"),"arithmetic")
        self.assertEqual(query_kind("Copy this number 1234",[],"single"),"copy")
        self.assertEqual(query_kind("Translate this number",[],"single"),"translate")
        self.assertEqual(query_kind("查甲。",["甲=1234，乙=5678。","更新甲为9101。"],"later"),"state")
        self.assertEqual(query_kind("甲=1234，乙=5678。查乙。",[],"single"),"lookup")
        self.assertEqual(family("Copy 98765"),family("Copy 00123"))
        self.assertNotEqual(family("Read 98765"),family("Copy 00123"))

    def test_exact_and_template_dedup(self):
        x=example()
        y=example(exact="other")
        z=example(source="added",exact="z")
        cell,=joint([x,x,y,z],COLUMNS_OUT)
        self.assertEqual((cell["base_rows"],cell["base_unique"],cell["base_templates"]),(3,2,1))
        self.assertEqual(cell["max_pairs_rows"],1)
        self.assertEqual(cell["max_pairs_unique"],1)
        self.assertEqual(cell["base_labels"],12)
        r=overlap([x,x._replace(band=band(789)),z,z._replace(band=band(789))],"a",MAIN)
        self.assertEqual((r["shared_cells"],r["base_exact"],r["base_rows"]),(2,1,2))

    def test_no_proxy_pooling(self):
        x=example()
        for k,v in dict(task="arithmetic",lang="en",shape="letters",chars="4",tokens="2",
                        band=band(955),history="first",arity="3").items():
            z=example("added",**{k:v})
            self.assertEqual(overlap([x,z],"main",MAIN)["max_pairs_rows"],0)
        target=example("literal_codes",pos="18",band=band(18))
        results=joint([x],COLUMNS_OUT,[key(target,COLUMNS_OUT)])
        self.assertEqual({r["support"] for r in results},{"base_only","neither"})
        d4=list(target_support([x],[target]))
        self.assertEqual(d4[0]["value_rows"],1)
        self.assertEqual(d4[0]["matched_rows"],0)
        self.assertEqual([band(k) for k in (17,18,67,68,127,128,511,512,767,768)],
                         ["0000-0017","0018-0067","0018-0067","0068-0127","0068-0127",
                          "0128-0511","0128-0511","0512-0767","0512-0767","0768-1023"])
        with self.assertRaises(ValueError):
            band(1024)


if __name__=="__main__":
    unittest.main()
