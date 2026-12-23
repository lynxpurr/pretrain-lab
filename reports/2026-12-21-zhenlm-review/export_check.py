"""Check the release example locally, and measure chat input lengths on Q8."""
import sys
from pathlib import Path

import torch
import transformers
from transformers import AutoModelForCausalLM, AutoTokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from json_probe import MODEL, request
from probes import SYSTEM, TOK


@torch.inference_mode()
def main():
    path = Path("out/hf-release-v2e-30b")
    tok = AutoTokenizer.from_pretrained(path,local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(path,dtype=torch.float16,local_files_only=True).cuda().eval()
    print("PyTorch",torch.__version__,"Transformers",transformers.__version__,"Ollama",request("version"))
    print("Params",sum(p.numel() for p in model.parameters()),"EOS",model.generation_config.eos_token_id)
    for q in ["请用一句话介绍杭州。","你叫什么名字？","1 加 2 等于多少？只回答数字。"]:
        messages = [{"role":"user","content":q}]
        args = tok.apply_chat_template(messages,add_generation_prompt=True,return_tensors="pt").to("cuda")
        n=args["input_ids"].size(1)
        full=model.generate(**args,max_new_tokens=80,do_sample=False)[0,n:].tolist()
        short=model.generate(**args,max_new_tokens=80,do_sample=False,eos_token_id=[0,2])[0,n:].tolist()
        print(q,"default tokens",len(full),"first im_end",full.index(2)+1 if 2 in full else "-",
              "paired EOS tokens",len(short),"prefix equal",full[:len(short)]==short)
    print(MODEL, "template",repr(request("show",{"model":MODEL})["template"]))
    turns = [("user","请记住编号 37。"),("assistant","好的。"),("user","告诉我编号。"),
             ("assistant","37。"),("user","我刚才说的编号是多少？")]
    for i in [1,3,5]:
        messages = [{"role":k,"content":v} for k,v in turns[:i]]
        options = {"temperature":0,"num_ctx":1024,"num_predict":1}
        result = request("chat",{"model":MODEL,"stream":False,"messages":messages,"options":options})
        prompt = "".join(f"<|im_start|>{k}\n{v}<|im_end|>\n" for k,v in [("system",SYSTEM)]+turns[:i])
        prompt += "<|im_start|>assistant\n"
        ref = request("generate",{"model":MODEL,"stream":False,"raw":True,"prompt":prompt,"options":options})
        print(i,"messages. Single-system reference length",len(TOK.encode(prompt).ids),
              "Ollama raw",ref.get("prompt_eval_count"),"Ollama chat",result.get("prompt_eval_count"))


if __name__=="__main__":
    main()
