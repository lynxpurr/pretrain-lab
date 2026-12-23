"""Small counterbalanced diagnostics for the two local SFT checkpoints."""
import csv
import random
import sys
from collections import defaultdict
from pathlib import Path

import torch
from tokenizers import Tokenizer

sys.path.insert(0,str(Path(__file__).resolve().parent))
from loss import load

TOK = Tokenizer.from_file("data/tokenizer-32k/tokenizer.json")
SYSTEM = Path("out/hf-gguf-release-v2e-30b/Modelfile-ZhenLM-140M-SFT-v2e-30b-q8").read_text().split(
    "<|im_start|>system\n",1)[1].split("<|im_end|>",1)[0]


def tasks():
    rng = random.Random(20261221)
    keys = "甲乙丙丁"
    for g in range(32):
        numbers = [str(v) for v in rng.sample(range(10,100),4)]
        info = "编号表："+"，".join(k+"="+v for k,v in zip(keys,numbers))+"。"
        for j,k in enumerate(keys):
            query = f"{k}的编号是多少？只回答数字。"
            yield "copy",g,j,[("user",f"编号是{numbers[j]}。请原样重复这个编号，只回答数字。")],numbers
            yield "lookup",g,j,[("user",info+query)],numbers
            yield "history",g,j,[("user","请记住这张表。"+info),("assistant","好的，我记住了。"),
                                  ("user",query)],numbers
        lo = rng.randrange(3,10)*10
        answers = [str(s) for s in rng.sample(range(lo,lo+10),4)]
        for j,s in enumerate(answers):
            a = rng.randint(10,int(s)-10)
            b = int(s)-a
            yield "add",g,j,[("user",f"{a} 加 {b} 等于多少？只回答数字。")],answers
    pairs = "cat猫 dog狗 cow牛 bird鸟 fish鱼 water水 fire火 flower花 car车 ship船 red红 green绿 black黑 white白 sky天 rain雨".split()
    for g in range(4):
        group = pairs[4*g:4*g+4]
        zh,en = [s[-1] for s in group],[s[:-1] for s in group]
        for j in range(4):
            for variant in [0,1]:
                q1 = [f"把英文单词 {en[j]} 翻译成中文，只给出一个汉字。",f"{en[j]} 的中文是什么？只写一个字。"][variant]
                q2 = [f"把“{zh[j]}”译成英文，只给出一个小写单词。",f"“{zh[j]}”的英语是什么？只写一个小写单词。"][variant]
                yield "en_zh",g+variant*4,j,[("user",q1)],zh
                yield "zh_en",g+variant*4,j,[("user",q2)],en


def token(s):
    t = TOK.encode(s).ids
    assert len(t)==1
    return t[0]


@torch.inference_mode()
def main():
    out = csv.writer(sys.stdout,lineterminator="\n")
    out.writerow(["model","system","task","group","slot","prompt","options","gold","top4","top1","answer","stopped","exact"])
    for model_id in ["sft3","sft30"]:
        m = load(model_id)
        for system in ([False,True] if model_id=="sft30" else [False]):
            by_len = defaultdict(list)
            for task,g,j,msgs,options in tasks():
                turns = ([("system",SYSTEM)] if system else [])+msgs
                text = "".join(f"<|im_start|>{role}\n{s}<|im_end|>\n" for role,s in turns)+"<|im_start|>assistant\n"
                ids = TOK.encode(text).ids
                by_len[len(ids)].append((task,g,j,text,options,ids))
            for n,items in by_len.items():
                for offset in range(0,len(items),32):
                    batch = items[offset:offset+32]
                    x = torch.tensor([row[-1] for row in batch],device="cuda")
                    logits = m(x)[0][:,-1,:].cpu()
                    generated = m.generate(x,32,greedy=True)[:,n:].cpu().tolist()
                    for (task,g,j,text,options,ids),scores,seq in zip(batch,logits,generated):
                        # Candidate strings are withheld from the prompt, except for the
                        # provided values in the table or copy request.
                        restricted = options[int(scores[[token(s) for s in options]].argmax())]
                        end = next((i for i,k in enumerate(seq) if k in (0,2)),len(seq))
                        answer = TOK.decode(seq[:end],skip_special_tokens=False)
                        correct = answer.strip()==options[j] and end<len(seq)
                        out.writerow([model_id,int(system),task,g,j,text," ".join(options),options[j],
                                      restricted,TOK.decode(seq[:1],skip_special_tokens=False),answer,
                                      int(end<len(seq)),int(correct)])
            sys.stdout.flush()


if __name__=="__main__":
    main()
