"""Hand-computed training boundaries, clipping and routing. CPU only."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from sft_turns import (HEADS, IGNORE, LF, parse_chat, check_replay, check_append, script,
                       shape, first_char, candidate, DIRECTIVE)
from sft_trace import shifted


def packed(ids,labels):
    return np.array(ids,dtype=np.uint16),np.array(labels,dtype=np.int16)


# User segment (six tokens) then assistant prefix, two content tokens, end and LF.
X=HEADS["user"]+[11,2,LF]+HEADS["assistant"]+[21,22,2,LF]
Y=[IGNORE]*9+[21,22,2]+[IGNORE]*2


class TestTurns(unittest.TestCase):
    def test_historical_shift_is_signed(self):
        x=np.array(X,dtype=np.uint16)
        mask=[int(l!=IGNORE) for l in Y]
        self.assertEqual(shifted(x,mask).tolist(),Y)
        clipped=shifted(x[:12],mask)
        self.assertEqual(clipped.dtype,np.int16)
        self.assertEqual(clipped.tolist(),Y[:11]+[IGNORE])

    def test_complete_header_and_end(self):
        x,y=packed(X+[0]*4,Y+[IGNORE]*4)
        turns,n=parse_chat(x,y)
        self.assertEqual((n,len(turns)),(14,2))
        self.assertEqual((turns[1].body,turns[1].end,turns[1].labels),(10,12,3))
        self.assertTrue(turns[1].finished)
        self.assertEqual(y[9],x[10])
        self.assertEqual(y[11],2)
        self.assertEqual(y[12],IGNORE)

    def test_cross_block_and_header_cut(self):
        for length,labels,state in [(7,0,"header_cut"),(9,0,"header_cut"),(10,0,"body_cut"),
                                    (11,1,"body_cut"),(12,2,"body_cut"),(13,3,"no_lf")]:
            x,y=packed(X[:length],Y[:length])
            y[-1]=IGNORE
            turns,_=parse_chat(x,y)
            self.assertEqual((turns[-1].state,turns[-1].labels),(state,labels))

    def test_unlabelled_and_tool(self):
        a=HEADS["assistant"]+[2,LF]+HEADS["tool"]+[27,2,LF]
        x,y=packed(a+X,[IGNORE]*len(a)+Y)
        turns,_=parse_chat(x,y)
        self.assertEqual([r.labels for r in turns],[0,0,0,3])
        x,y=packed(X[:6],[IGNORE]*6)
        self.assertEqual(parse_chat(x,y)[0][0].labels,0)

    def test_reject_bad_alignment(self):
        x,y=packed(X+[0,0],Y+[IGNORE]*2)
        for i,bad in [(1,201),(8,21),(9,22),(10,IGNORE),(11,IGNORE),(12,201),(14,0)]:
            z=y.copy()
            z[i]=bad
            with self.assertRaises(ValueError):
                parse_chat(x,z)
        for i,bad in [(1,18),(2,9),(3,1),(12,3),(13,5),(15,42)]:
            z=x.copy()
            z[i]=bad
            with self.assertRaises(ValueError):
                parse_chat(z,y)

    def test_replay_is_not_padding(self):
        x,y=packed([[1,2,0,3]],[[2,0,3,IGNORE]])
        check_replay(x,y)
        y[0,1]=IGNORE
        with self.assertRaises(ValueError):
            check_replay(x,y)

    def test_append_only(self):
        x,y=packed(X+[0]*60,Y+[IGNORE]*60)
        a,b=packed(X*5+[0]*4,Y*5+[IGNORE]*4)
        self.assertEqual(len(check_append(x,y,a,b,14,70)),8)
        for i in (0,23,25,71):
            z=b.copy()
            z[i]=99
            with self.assertRaises(ValueError):
                check_append(x,y,a,z,14,70)

    def test_surface_controls(self):
        self.assertEqual([script(s) for s in [None,"42","回答","Answer","答ABC"]],
                         ["unknown","other","zh","en","mixed"])
        self.assertEqual([shape(s) for s in ["012","Mia","T24","1234 seats","答案是5。","5+5","中文"]],
                         ["digits","letters","alnum","digit_plus","intro","digit_plus","other"])
        self.assertEqual(first_char("一"),"han")
        self.assertEqual(candidate("12","112"),"none")
        self.assertEqual(candidate("12","12 items"),"only")
        self.assertEqual(candidate("12 seats","12 items"),"extra")
        self.assertFalse(DIRECTIVE.search("the only solution"))
        self.assertTrue(DIRECTIVE.search("只输出编号。"))


if __name__=="__main__":
    unittest.main()
