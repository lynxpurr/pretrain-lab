"""Diagnose answer-token choice separately from whole-output compliance."""
import csv
import sys
from collections import defaultdict
from pathlib import Path

import torch
from tokenizers import Tokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from loss import MODELS, load

TOK = Tokenizer.from_file("data/tokenizer-32k/tokenizer.json")


def items():
    for op,lo,hi in [("+",1,9),("*",1,9),("+",10,89)]:
        for a in range(lo,hi+1):
            for b in range(lo,hi+1):
                result = a*b if op=="*" else a+b
                if result>99:
                    continue
                task = ("mul1" if op=="*" else "add1" if hi==9 else
                        "add2_carry" if a%10+b%10>=10 else "add2_no_carry")
                verb = "乘以" if op=="*" else "加"
                chat = f"<|im_start|>user\n{a} {verb} {b} 等于多少？只回答数字。<|im_end|>\n<|im_start|>assistant\n"
                for style,prompt in [("chat",chat),("formula",f"{a}{op}{b}="),
                                     ("prefill",chat+f"{a}{op}{b}=")]:
                    ids = TOK.encode(prompt).ids
                    target = TOK.encode(str(result)).ids
                    assert TOK.encode(prompt+str(result)).ids==ids+target and len(target)==1
                    yield task,style,result,ids


@torch.inference_mode()
def main():
    labels = [TOK.encode(str(i)).ids for i in range(100)]
    assert all(len(x)==1 for x in labels)
    digits = torch.tensor([v[0] for v in labels],device="cuda")
    groups = defaultdict(list)
    for task,style,gold,ids in items():
        groups[task,style,len(ids)].append((gold,ids))
    w = csv.writer(sys.stdout,lineterminator="\n")
    w.writerow(["model","task","prefix","n","first_token_exact","best_of_00_99"])
    for name in MODELS:
        m = load(name)
        counts = defaultdict(lambda:[0,0,0])
        for (task,style,_),data in groups.items():
            nums = counts[task,style]
            for i in range(0,len(data),128):
                gold,rows = zip(*data[i:i+128])
                answer = torch.tensor(gold,device="cuda")
                logits = m(torch.tensor(rows,device="cuda"))[0][:,-1,:]
                nums[0] += len(gold)
                nums[1] += int((logits.argmax(1)==digits[answer]).sum())
                nums[2] += int((logits[:,digits].argmax(1)==answer).sum())
        for key,nums in counts.items():
            w.writerow([name,*key,*nums])
        sys.stdout.flush()
        del m


if __name__ == "__main__":
    main()
