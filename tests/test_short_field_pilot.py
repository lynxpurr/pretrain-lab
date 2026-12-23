"""Check field-only scoring without checkpoints or tokenizer files."""
from collections import defaultdict
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from short_field_pilot import field_rows, score


class FieldTest(unittest.TestCase):
    def test_join_and_extraction(self):
        groups = defaultdict(list)
        for r in field_rows():
            groups[r["task"],r["lang"],r["unit"],r["form"]].append(r)
        self.assertEqual(len(groups),72)
        for (task,lang,unit,form),rows in groups.items():
            self.assertEqual(len(rows), 2 if task=="person" else 3)
            self.assertEqual(len({r["messages"][0]["content"].split("\n")[0] for r in rows}),1)
            for r in rows:
                answer = r["values"][r["field"]]
                self.assertTrue(score(r," "+answer,"im_end")["exact"])
                self.assertFalse(score(r,answer,"length")["exact"])
                self.assertFalse(score(r,"Answer "+answer,"eos")["exact"])
                for other,value in r["values"].items():
                    marked = score(r,value,"eos")
                    self.assertEqual(marked["other"],other!=r["field"])
                    self.assertEqual(marked["swapped"],{other,r["field"]}=={"day","deadline"})


if __name__ == "__main__":
    unittest.main()
