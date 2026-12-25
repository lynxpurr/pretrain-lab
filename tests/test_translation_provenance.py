"""F19 controls with synthetic conversations. No corpus or model calls."""
from pathlib import Path
import sys
import unittest

import numpy as np
from tokenizers import Tokenizer, models

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from translation_frame import VIEWS, group, sample
from translation_trace import reconstruct
from translation_report import estimates, populations, summary
from translation_review import route
from sft_turns import END, IGNORE, parse_chat


def example(pool, k, eligible=1, labels=4):
    return dict(pool=pool, pair=pool+str(k), labels=labels, eligible=eligible, context="first",
                blocked=1-eligible, question=f"Question {pool} {k}", answer=f"Answer {k}",
                earlier=[], following=0, source="raw", category="mined_plain", turn=0, line=k,
                clipped=0, pair_clipped=0, auxiliary=0)


class ProvenanceTests(unittest.TestCase):
    def test_review_queue_is_context_first(self):
        q = "将英文翻译成中文。"
        ask = "请提供英文原文。"
        self.assertEqual(route(q,ask,[]),"ask_cue")
        self.assertEqual(route(q,ask+"例如，给出一段文字。",[]),"ask_with_extra")
        self.assertEqual(route(q,ask,[dict(content="An earlier source.")]),"prior_context")
        self.assertEqual(route(q,ask,[dict(content="")]),"ask_cue")
        self.assertEqual(route(q,q,[]),"instruction_cue")
        self.assertEqual(route(q,"无关内容。",[]),"inspect_other")
        self.assertEqual(route("将英文翻译成中文：It is sunny.",ask,[]),"outside")
        # Even a nonempty ask cue can coexist with unsupported assertions.
        self.assertEqual(route(q,"这篇文章讨论音乐。"+ask,[]),"ask_cue")

    def test_candidate_definitions(self):
        self.assertEqual(group("将一段英文文本翻译成中文。"),"missing")
        self.assertEqual(group("将以下文本翻译成英文：你好，朋友。"),"to_en")
        self.assertEqual(group("Translate this into Chinese:\nIt is sunny."),"to_zh")
        self.assertIsNone(group("将以下文本翻译成英文：already English"))
        self.assertIsNone(group("把下句翻译成中文：Hi!"))
        self.assertIsNone(group("How do I use a translator?"))
        self.assertIsNone(group("将下段翻译成中文或翻译成英文：This example is bilingual 你好朋友"))

    def test_mask_and_multiturn(self):
        tok = Tokenizer(models.WordLevel({"<u>":7,"hello":8,"你好":9}, unk_token="<u>"))
        messages = [dict(role="user",content="hello"),dict(role="assistant",content="你好"),
                    dict(role="user",content="translate"),dict(role="assistant",content="hello")]
        ids, labels, size = reconstruct(tok,messages)
        self.assertEqual(size,len(ids))
        self.assertEqual([int(v) for v in labels if v != IGNORE],[9,END,8,END])
        turns, used = parse_chat(np.array(ids),labels)
        self.assertEqual((len(turns),used),(4,size))
        damaged = labels.copy()
        damaged[0] = 99
        with self.assertRaises(ValueError):
            parse_chat(np.array(ids),damaged)
        partial, lab, orig = reconstruct(tok,messages,size-2)
        t,_ = parse_chat(np.array(partial),lab)
        self.assertEqual(orig,size)
        self.assertFalse(t[-1].finished)
        self.assertEqual(lab[-1], IGNORE)

    def test_no_future_leak_and_cross_view_copies(self):
        rows = [example(g,k) for g in ("missing","to_zh","to_en") for k in (1,2)]
        rows.extend([example("missing",1),example("missing",5,eligible=0)])
        sizes, ballot, links = sample(rows)
        self.assertEqual(len(sizes),9)
        self.assertEqual(len(ballot),6)
        self.assertFalse(any(set(r)-{"id","question","answer"} for r in ballot))
        self.assertNotIn("missing5",[r["key"] for r in links])
        duplicate, = [r for r in links if r["key"]=="missing1"]
        self.assertEqual([duplicate[k] for k in VIEWS],[1,2,8])
        self.assertEqual(sample(rows[::-1]), (sizes,ballot,links))
        with self.assertRaises(ValueError):
            sample([*rows,dict(rows[0],answer="wrong")])

    def test_writer_and_upstream_duplicates(self):
        first = example("missing",1)
        part = [first,first,dict(first,line=2),dict(first,line=3,pair="other",answer="ask")]
        s = summary(part)
        self.assertEqual((s["writes"],s["source_turns"],s["pairs"]),(4,3,2))
        self.assertEqual((s["repeats_from_writer"],s["duplicate_source_pairs"]),(1,1))
        self.assertEqual((s["multianswer_exact"],s["most_answers"]),(1,2))
        self.assertEqual(summary([])["most_answers"],0)
        with self.assertRaises(ValueError):
            populations([dict(first,eligible=1,blocked=1)])

    def test_per_view_estimates_and_rejections(self):
        rows = [example(g,k) for g in ("missing","to_zh","to_en") for k in (1,2)]
        rows.append(example("missing",1))
        sizes, _, links = sample(rows)
        decisions = [dict(r,outcome="ask" if r["key"]=="missing1" else "other") for r in links]
        out = estimates(sizes,decisions)
        actual = {r["view"]:r["hits"] for r in out if r["metric"]=="asks"}
        self.assertEqual(actual,dict(pair=1,write=2,label=8))
        for r in out:
            self.assertEqual(r["low_pct"],r["high_pct"])
        with self.assertRaises(ValueError):
            estimates(sizes[:-1],decisions)
        with self.assertRaises(ValueError):
            estimates(sizes,decisions[:-1])


if __name__ == "__main__":
    unittest.main()
