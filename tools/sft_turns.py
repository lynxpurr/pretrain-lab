"""Structural checks for the ZhenLM packed SFT format. No model or checkpoint required."""
from dataclasses import dataclass
import re

import numpy as np

IGNORE = -100
START, END, PAD, LF = 1, 2, 0, 201
HEADS = {
    "user": [1,23062,201], "assistant":[1,949,15893,201],
    "system":[1,26248,201], "tool":[1,86,1448,201],
}
BY_FIRST = {head[1]:role for role,head in HEADS.items()}


def require(ok, message):
    if not ok:
        raise ValueError(message)


@dataclass(frozen=True)
class Turn:
    role: str
    start: int
    body: int
    end: int  # position of im_end, or first position beyond the available data
    state: str

    @property
    def finished(self):
        return self.state in ("complete","no_lf")

    @property
    def labels(self):
        if self.role!="assistant" or self.body==self.end:
            return 0
        return self.end-self.body+int(self.finished)


def parse_chat(tokens, labels):
    """Infer boundaries from input IDs alone, then independently reconstruct the loss mask."""
    require(len(tokens)==len(labels)>0,"different sequence lengths")
    width=len(tokens)
    ids=tokens.tolist()
    used=ids.index(PAD) if PAD in ids else width
    require(not any(ids[used:]),"nonpadding after padding")
    expected=np.full(width,IGNORE,dtype=np.int16)
    i=0
    turns=[]
    while i<used:
        require(ids[i]==START,"missing start at %d"%i)
        role=BY_FIRST.get(ids[i+1]) if i+1<used else "partial"
        require(role is not None,"unknown role at %d"%i)
        header=HEADS[role] if role!="partial" else [START, -1]
        j=i+len(header)
        require(ids[i:min(j,used)]==header[:used-i],"bad header at %d"%i)
        if j>used:
            require(used==width,"header clipped before padding")
            turns.append(Turn(role,i,used,used,"header_cut"))
            break
        try:
            end=ids.index(END,j,used)
        except ValueError:
            end=used
        require(START not in ids[j:end],"nested start marker")
        if end==used:
            require(used==width,"unterminated message before padding")
            state="body_cut"
        elif end+1==used:
            require(used==width,"missing message newline before padding")
            state="no_lf"
        else:
            require(ids[end+1]==LF,"bad message newline")
            state="complete"
        turn=Turn(role,i,j,end,state)
        turns.append(turn)
        if turn.labels:
            expected[j-1:j-1+turn.labels]=tokens[j:j+turn.labels]
        i=end+2
    if not np.array_equal(expected,labels):
        k=int(np.flatnonzero(expected!=labels)[0])
        raise ValueError(f"label at {k}: expected {expected[k]}, found {labels[k]}")
    return turns,used


def check_replay(tokens,labels):
    require(tokens.shape==labels.shape and tokens.ndim==2,"bad replay shape")
    require(np.all(labels[:,-1]==IGNORE) and np.array_equal(tokens[:,1:],labels[:,:-1]),
            "replay shift or boundary")


def check_append(x,y,X,Y,lo,hi):
    require(2<=lo<hi<=len(x) and x[lo-2:lo].tolist()==[END,LF],"not a closed tail")
    require(not x[lo:].any() and np.all(y[lo-1:]==IGNORE),"nonempty original tail")
    require(np.array_equal(x[:lo],X[:lo]) and np.array_equal(y[:lo],Y[:lo]),"changed prefix")
    require(X[lo]==START and X[hi-2:hi].tolist()==[END,LF] and not X[hi:].any()
            and np.all(Y[hi-1:]==IGNORE),"bad appended interval")
    turns,used=parse_chat(X[lo:hi],Y[lo:hi])
    require(used==hi-lo and [t.role for t in turns]==["user","assistant"]*4,
            "unexpected inserted turns")
    return turns


HAN=re.compile(r"[\u3400-\u9fff]")
LATIN=re.compile("[a-zA-Z]")
VALUE=re.compile("[A-Za-z0-9]+")
DIRECTIVE=re.compile(r"只(?:需|要)?(?:输出|给出|写|回复|回|答|返回)|仅(?:需)?(?:输出|给出|写|回复|返回)|不要解释|无需解释|"
                     r"\b(?:only (?:give|return|reply|output|write|provide)|(?:give|return|reply|output|write|provide) only|"
                     r"no (?:explanation|other words|extra words)|just (?:the (?:answer|value|number|name)|output))\b",re.I)
EXPLAIN=re.compile(r"^(?:为了|要(?:计算|解决|回答|确定)|首先|我们(?:可以|需要|要)|根据|当然|这个问题|"
                   r"to (?:find|calculate|solve|answer|determine)|first\b|let['’]?s\b|we (?:can|need|will)|"
                   r"sure\b|certainly\b|the answer is\b|答案(?:是|为|[:：]))",re.I)


def script(text):
    if text is None:
        return "unknown"
    han,latin=bool(HAN.search(text)),bool(LATIN.search(text))
    if han and latin:
        return "mixed"
    if han:
        return "zh"
    return "en" if latin else "other"


def shape(text):
    if not text:
        return "empty"
    if VALUE.fullmatch(text):
        if text.isdigit():
            return "digits"
        return "letters" if text.isalpha() else "alnum"
    if EXPLAIN.match(text):
        return "intro"
    if text[0] in "0123456789":
        return "digit_plus"
    return "other"


def first_char(text):
    if not text:
        return "empty"
    if text[0] in "0123456789":
        return "digit"
    if LATIN.match(text):
        return "latin"
    return "han" if HAN.match(text) else "other"


def candidate(text, user):
    """Leading ASCII value copied verbatim from a user turn. English words need a capital."""
    if not user:
        return "none"
    prefix=VALUE.match(text)
    if not prefix:
        return "none"
    value=prefix.group()
    if not any(c.isdigit() for c in value) and not re.fullmatch("[A-Z][a-z]{2,}", value):
        return "none"
    if not any(m.group()==value for m in VALUE.finditer(user)):
        return "none"
    return "only" if len(value)==len(text) else "extra"


# Post-sample sensitivity analysis. These are lexical cues, not semantic labels.
VALUE_REQUEST=re.compile(
    r"(?:只|仅)(?:需|要)?(?:输出|答|回答|回复|返回|写|给出|给|回)(?:一个|对应的?|这个|它的|原始的|该)?"
    r"(?:阿拉伯数字|数字|数值|姓名|人名|名字|代号|编号|编码|代码值|序列号|值)"
    r"|\b(?:(?:output|give|return|write|answer with|reply with) (?:only |just )(?:the |a )?"
    r"(?:name|number|digits|value|code)|(?:the )?(?:name|number|digits|value|code) only)\b",re.I)
