"""CPU-only D3 regressions for cluster resampling, the ledger and the review seal."""
import hashlib
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from short_response_report import group_score, ledger, paired, sealed, write_csv


class ReportTests(unittest.TestCase):
    def test_complete_cluster_sampling(self):
        a,b={},{}
        for k in range(16):
            # Gains/losses cancel within each unit in every bootstrap draw.
            a[k]=dict(unit=k//2,clear=k%2,ended=1)
            b[k]=dict(unit=k//2,clear=1-k%2,ended=1)
        row,=paired(a,b,["clear"])
        self.assertEqual((row["units"],row["gain"],row["loss"],row["low"],row["high"]),(8,8,8,0,0))
        b[0]["unit"]=22
        with self.assertRaises(ValueError):
            list(paired(a,b,["clear"]))
        b.pop(0)
        with self.assertRaises(ValueError):
            list(paired(a,b,["clear"]))

    def test_floors(self):
        row=lambda x,e: {0:dict(unit=0,clear=x,ended=e)}
        for x,e,status in [(0,0,"all_zero"),(1,0,"no_coverage"),(1,1,"zero_baseline")]:
            info,=paired(row(x,1),row(0,e),["clear"])
            self.assertEqual(info["status"],status)

    def test_missing_pair_and_extractive(self):
        a=dict(task="person",source="d2",field="name",unit="a",stop="im_end",strict=1,
               clear=1,conservative=1,diagnosis="strict",flags="")
        b=dict(a,field="code",strict=0,conservative=0,diagnosis="explicit_correct",flags="extractive")
        result=group_score([a,b])
        self.assertEqual((result["strict"],result["clear"],result["conservative"]),(0,1,0))
        for rows in ([a],[a,a],[a,dict(b,unit="b")],[a,dict(b,stop="length")]):
            with self.assertRaises(ValueError):
                group_score(rows)
        totals=list(ledger([a,a,b]))
        self.assertEqual(sum(r["rows"] for r in totals),3)
        self.assertEqual(sum(r["explicit_correct"] for r in totals),1)

    def test_decisions_tamper(self):
        with TemporaryDirectory() as dest:
            folder=Path(dest)
            rows=[dict(uid=str(i)) for i in range(407)]
            parts=("anonymous.csv","pilot.csv","pilot-v2.csv","d1.csv","events.csv","decisions.csv")
            blocks=(rows,rows[:16],rows[:16],rows[16:244],rows[244:],rows)
            contents=[]
            for name, block in zip(parts,blocks,strict=True):
                path=folder/name
                write_csv(path,block)
                contents.append(hashlib.sha256(path.read_bytes()).hexdigest()+"  "+name)
            (folder/"decisions.sha256").write_text("\n".join(contents)+"\n")
            self.assertEqual(sealed(folder),rows)
            with (folder/"d1.csv").open("a") as f:
                f.write("duplicate\n")
            with self.assertRaises(ValueError):
                sealed(folder)


if __name__=="__main__":
    unittest.main()
