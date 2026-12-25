"""F18 public tests. No private judgments, samples or weights are required."""
from collections import Counter
from itertools import combinations
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from quality_design import CAPS, SOURCES, VIEWS, draws, zero_upper
from quality_report import FIELDS, aggregate, estimate, keyed, upper, validate


class DesignTests(unittest.TestCase):
    def test_duplicate_weights_and_rare_census(self):
        hit, cells = draws("base",{"a":("edge",2),"b":("edge",1)})
        self.assertEqual(hit["a"],{"unique":1,"written":2})
        self.assertEqual(hit["b"],{"unique":1,"written":1})
        edge = [r for r in cells if r["layer"]=="edge"]
        self.assertEqual([r["sampled"] for r in edge],[2,3])
        self.assertEqual([r["distinct_drawn"] for r in edge],[2,2])
        self.assertEqual(len(cells),2*len(CAPS))

    def test_rank_order_and_limits(self):
        frame = {str(k):("random", 2+k%3) for k in range(80)}
        a,t = draws("base",frame)
        self.assertEqual((a,t),draws("base",dict(reversed(list(frame.items())))))
        self.assertNotEqual(a,draws("base",frame,seed=8)[0])
        for source, limit in (("base",32),("added",12)):
            sample, sizes = draws(source,frame)
            for view in VIEWS:
                self.assertEqual(sum(n[view] for n in sample.values()),limit)
            self.assertTrue(all(r["sampled"]==0 for r in sizes if r["layer"]!="random"))
        with self.assertRaises(ValueError):
            draws("base",{"x":("random",0)})

    def test_exact_finite_bounds(self):
        for N in range(1,11):
            for n in range(1,N+1):
                pos = list(combinations(range(N),n))
                for k in range(n+1):
                    accepted = [m for m in range(N+1) if
                                sum(sum(i<m for i in obs)<=k for obs in pos)*20 >= len(pos)]
                    self.assertEqual(upper(N,n,k,20),max(accepted))
                self.assertEqual(zero_upper(N,n),upper(N,n,0,20))
        self.assertEqual(zero_upper(738992,32),66040)
        self.assertEqual(zero_upper(12,12),0)

    def test_weight_estimate(self):
        e = estimate([(100,10,1),(10,10,9)])
        self.assertEqual((e["hits"],e["drawn"],e["estimated"]),(10,20,19))
        self.assertTrue(e["low_pct"] <= e["pct"] <= e["high_pct"])
        exact = estimate([(3,3,2),(1,1,0)])
        self.assertEqual((exact["pct"],exact["low_pct"],exact["high_pct"]),(50,50,50))

    def test_reject_invalid_review(self):
        with self.assertRaises(ValueError):
            keyed([dict(id="1"),dict(id="1")])
        with self.assertRaises(ValueError):
            validate(dict(task="ambiguous",quality="ok"))
        with self.assertRaises(ValueError):
            validate(dict(task="event",quality="na"))
        with self.assertRaises(ValueError):
            validate(dict(task="other",quality="error"))

    def test_double_draw_counts_once_per_view(self):
        m = [dict(source="base",layer="edge",id="1",tr="1",note="0",pair="a",
                  repeats="2",unique="1",written="2")]
        d = [dict(id="1",task="en_zh",quality="ok",reason="test",explicit="0",combined="0",
                  **{k:"na" for k in FIELDS})]
        fake = [row for src in SOURCES for row in
                draws(src,{"a":("edge",2)} if src=="base" else {})[1]]
        output = aggregate(m,d,fake)
        self.assertEqual([r["n"] for r in output["cells"]],[1,2])
        self.assertEqual(output["review"][0]["reviewed"],1)
        with self.assertRaises(ValueError):
            aggregate([dict(m[0],written="3")],d,fake)


if __name__ == "__main__":
    unittest.main()
