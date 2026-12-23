"""CPU controls for label alignment and repeated, partially covered windows."""
from collections import Counter
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from sft_turns import END, HEADS, IGNORE, LF, VALUE_REQUEST
from sft_exposure import overlap, runs, WIDTH
from sft_supervision import capture_prompts


class ExposureTests(unittest.TestCase):
    def test_overlap_matches_scalar(self):
        width=8
        starts=np.array([1,5,5,8,10,13,19,23,24,32])
        spans=[(i,j) for i in range(1,39) for j in range(i,i+width)]
        first,last=np.array(spans).T
        users=np.maximum(-1,first-3)
        result=overlap(starts,width,first,last,users)
        for i,(a,b) in enumerate(spans):
            counts=Counter()
            for left in starts:
                right=left+width-1
                if right<a or b<left:
                    continue
                n=min(b,right)-max(a,left)+1
                counts["read"]+=n
                counts["first"]+=int(left<=a)
                counts["last"]+=int(b<=right)
                if left>a:
                    counts["left_cut"]+=1
                    counts["left_labels"]+=n
                elif right<b:
                    counts["right_cut"]+=1
                    counts["right_labels"]+=n
                else:
                    counts["full"]+=1
                    counts["prompt_and_full"]+=int(left<=users[i])
            for k,values in result.items():
                self.assertEqual(values[i],counts[k],(a,b,k))

    def test_replay_exclusion(self):
        x=np.zeros((5,WIDTH),dtype=np.uint16)
        y=np.full((5,WIDTH),IGNORE,dtype=np.int16)
        x[0,0:4]=HEADS["assistant"]
        y[::4,:-1]=x[::4,1:]
        for i in (1,2):
            x[i,:6]=HEADS["user"]+[41,END,LF]
            x[i,6:10]=HEADS["assistant"]
            x[i,10:13]=[13,END,LF]
            y[i,9:11]=[13,END]
        x[3,:4]=HEADS["assistant"]
        y[3,3]=17
        f,l,q,closed=runs(x,y)
        self.assertEqual(f.tolist(),[WIDTH+9,2*WIDTH+9,3*WIDTH+3])
        self.assertEqual(l.tolist(),[WIDTH+10,2*WIDTH+10,3*WIDTH+3])
        self.assertEqual(q.tolist(),[WIDTH,2*WIDTH,-1])
        self.assertEqual(closed.tolist(),[True,True,False])
        y[2,8]=42
        with self.assertRaises(ValueError):
            runs(x,y)

    def test_actual_native_serialization_without_forward(self):
        class Capture:
            def encode(self,text,add_special_tokens):
                self.text=text
                if add_special_tokens:
                    raise ValueError("special tokens")
                return type("Encoding",(),{"ids":[len(text)]})()
        tok=Capture()
        rows=[{"messages":[dict(role="user",content="test")],"task":"fields"}]
        ids=capture_prompts(tok,rows)
        self.assertEqual(tok.text,"<|im_start|>user\ntest<|im_end|>\n<|im_start|>assistant\n")
        self.assertEqual(ids,[[len(tok.text)]])

    def test_directive_precision(self):
        for s in ("Answer with the number only.","Output only the code.","请只回答数字","只输出姓名。"):
            self.assertIsNotNone(VALUE_REQUEST.search(s))
        for s in ("Return only rows from this table","只回答一个问题","请只输出函数的结果"):
            self.assertIsNone(VALUE_REQUEST.search(s))


if __name__=="__main__":
    unittest.main()
