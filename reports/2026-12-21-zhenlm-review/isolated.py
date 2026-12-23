"""Reconstruct the archived SFT val file and remove other dialogues from context."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from tokenizers import Tokenizer

sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(Path("tools").resolve()))
from build_sft import conversation_segments
from loss import load, score

B = 1024
ROOT = Path("data/sft-mix-v2e")


def restore():
    tok = Tokenizer.from_file("data/tokenizer-32k/tokenizer.json")
    heads = {k:tok.encode("<|im_start|>"+k+"\n").ids for k in ("user","assistant","system")}
    end = tok.encode("<|im_end|>\n").ids
    x = np.fromfile(ROOT/"val.bin",dtype=np.uint16).reshape(-1,B)
    y = np.fromfile(ROOT/"val.labels.bin",dtype=np.int16).reshape(-1,B)
    meta = json.loads((ROOT/"meta.json").read_text())
    expected = meta["val"]["conversations"]
    items = []
    i,pos = 0,0
    with Path(meta["source"]).open() as f:
        for line_no,line in enumerate(f,1):
            if int.from_bytes(hashlib.blake2b(line.encode(),digest_size=8).digest(),"little")%100:
                continue
            conv = json.loads(line)["conversations"]
            ids,mask,n=conversation_segments(tok,conv,heads,end)
            if not n or not ids:
                continue
            ids,mask=ids[:B],mask[:B]
            if pos+len(ids)>B:
                assert np.all(x[i,pos:]==0) and np.all(y[i,pos:]==-100)
                pos=0
                i+=1
            labels = np.where(mask[:-1],ids[1:],-100)
            assert np.array_equal(x[i,pos:pos+len(ids)],ids)
            assert np.array_equal(y[i,pos:pos+len(ids)-1],labels)
            assert y[i,pos+len(ids)-1]==-100
            items.append((i,pos,len(ids),sum(m["role"]=="user" for m in conv)))
            pos+=len(ids)
            if len(items)==expected:
                break
    assert i==len(x)-1 and len(items)==expected and np.all(x[i,pos:]==0)
    print("Restored",len(items),"dialogues. Last source row",line_no,
          "multiple user turns",sum(r[3]>1 for r in items),"non-first",sum(r[1]>0 for r in items))
    return x,y,items


def main():
    x,y,items = restore()
    xx = np.zeros((len(items),B),np.uint16)
    yy = np.full((len(items),B),-100,np.int16)
    for j,(i,pos,n,_) in enumerate(items):
        xx[j,:n] = x[i,pos:pos+n]
        yy[j,:n] = y[i,pos:pos+n]
    assert np.array_equal(y[y!=-100],yy[yy!=-100])
    # Same padded width and batch size as loss.py, identical label sequence.
    for name in ("sft3","sft30"):
        model = load(name)
        losses = score(model,xx,yy).reshape(yy.shape)
        active = yy!=-100
        nll = (losses*active).sum()/active.sum()
        print(name,"labels",active.sum(),"isolated PPL",round(np.exp(nll),6),flush=True)
        del model


if __name__=="__main__":
    main()
