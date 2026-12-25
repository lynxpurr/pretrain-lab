"""Offline F16 controls, including examples where surface tests cannot grade meaning."""
from collections import Counter
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from retention_sources import ARMS, inventory, check_history, unique, validate_record, verify_extension
from retention_checks import checks, screen
from retention_audit import decide, pair, slices


def translation(answer, **kw):
    row = dict(task="translate", source="Kai did not sell 17 books yesterday.",
               reference="Kai昨天没有卖出17本书。", name="Kai", number=17, lang="zh",
               negative=True, stop="im_end", answer=answer, prior="not_reviewed",
               messages=[dict(role="user", content="Translate into Chinese.\nKai did not sell 17 books yesterday.")])
    return dict(row, **kw)


def notice(answer, **kw):
    # The English k1 notice uses October even though the Chinese month field is 9.
    row = dict(task="long", lang="en", pool="k1", month=9, month_en="October", day=13,
               deadline=10, capacity=46, event="art class", lo=3, hi=5, facts=3,
               messages=[dict(role="user",content="Write a notice for an art class on October 13 with "
                              "46 places. Registration closes on October 10.")],
               stop="im_end", answer=answer, prior="not_reviewed")
    return dict(row, **kw)


class RetentionTests(unittest.TestCase):
    def test_translation_layers(self):
        gold = "Kai昨天没有卖出17本书。"
        self.assertTrue(checks(translation(gold))["proxy"])
        for text in ("Kai 17", "Kai昨天卖出17本书。", "Kai没有卖出17本书。", "Kai昨天没有卖出117本书。",
                     "KaiX昨天没有卖出17本书。", gold+" 45", "Kai did not sell 17 books yesterday.",
                     "Translate into Chinese.\n"+gold, "Kai did not sell 17 books yesterday.\n"+gold):
            self.assertFalse(checks(translation(text))["proxy"], text)
        self.assertFalse(checks(translation(gold, stop="length"))["proxy"])
        wrong_action = checks(translation("Kai昨天没有买入17本书。"))
        self.assertEqual((wrong_action["proxy"],wrong_action["reference"],wrong_action["wide"]), (1,0,1))
        self.assertTrue(checks(translation("Kai昨天没有卖出17本书。附注 note"))["wide"])

    def test_reverse_translation(self):
        args = dict(lang="en", source="Kai昨天没有卖出17本书。", reference="Kai did not sell 17 books yesterday.")
        self.assertTrue(checks(translation(args["reference"], **args))["proxy"])
        self.assertFalse(checks(translation("Kai did not sell 17 books.", **args))["proxy"])
        self.assertFalse(checks(translation("Kai sold 17 books yesterday.", **args))["proxy"])
        self.assertFalse(checks(translation("Kai未卖出17本书 yesterday.", **args))["proxy"])

    def test_notice_roles_and_shortcuts(self):
        gold = "Join the art class on October 13 with 46 places. Registration closes on October 10. Bring a pen."
        self.assertTrue(checks(notice(gold))["proxy"])
        swapped = gold.replace("13","XX").replace("10","13").replace("XX","10")
        self.assertTrue(checks(notice(swapped))["literals"])
        for text in (swapped, gold.replace("46 places", "46 boxes"),
                     gold.replace("October","September"),gold+" Bring 33 pens.",
                     gold.replace("Bring a pen.","Include one tip."),notice("")["messages"][0]["content"]):
            self.assertFalse(checks(notice(text))["proxy"], text)
        self.assertTrue(checks(notice(gold.replace("Bring a pen.","Check the made-up schedule.")))["proxy"])
        self.assertFalse(checks(notice(gold, stop="length"))["wide"])
        self.assertTrue(checks(notice(gold.replace("October 10", "October 010")))["wide"])

    def test_not_applicable_deadline(self):
        row = notice("手工课于9月13日举行，限46人。请带好纸笔。", lang="zh", facts=2, lo=2, hi=3,
                     event="手工课", messages=[dict(role="user",content="手工课在9月13日举行，限46人。")])
        out = checks(row)
        self.assertEqual((out["needs_deadline"],out["deadline_bound"],out["proxy"]), (0,0,1))

    def test_reject_wrong_records(self):
        raw = dict(case_id="a", answer="x", stop="eos", prompt_tokens=12, answer_tokens=1)
        for attrs in (dict(case_id="b"),dict(stop="length"),dict(answer_tokens=64),dict(prompt_tokens=980)):
            with self.assertRaises(ValueError):
                validate_record(dict(case_id="a"), dict(raw,**attrs), 64)
        with self.assertRaises(ValueError):
            unique([raw,raw],["case_id"])
        extra = dict(raw, prefix128={k:raw[k] for k in ("answer","answer_tokens","stop")})
        verify_extension(raw, extra)
        with self.assertRaises(ValueError):
            verify_extension(raw,dict(extra,answer="y"))
        cut = dict(raw, stop="length",answer="abc\ufffd",answer_tokens=128)
        extended = dict(extra, answer="abc篆", prefix128={k:cut[k] for k in ("answer","answer_tokens","stop")})
        verify_extension(cut,extended)
        with self.assertRaises(ValueError):
            verify_extension(cut,dict(extended,answer="different"))

    def test_screen_is_arm_free_and_deduplicated(self):
        base = translation("Kai昨天没有卖出17本书。")
        sheet = screen([dict(base,arm="S0_42"),dict(base,arm="S2_42")])
        self.assertEqual(len(sheet), 1)
        self.assertFalse({"arm","pool","prior","case_id"}.intersection(sheet[0]))
        self.assertFalse(screen([dict(base,prior="pass")]))

    def test_family_gate_and_paired_flips(self):
        rows = [dict(task="translate",pool="guards",lang="en",case_id=str(i),unit="a",status="original",
                     arm=arm, conflict=0, confirmed=1) for i in (1,2) for arm in ARMS]
        self.assertEqual(decide(slices(rows))[0]["decision"], "indeterminate")
        for r in rows:
            r["unit"] = r["case_id"]
        self.assertEqual(decide(slices(rows))[0]["decision"], "review_design")
        rows[1]["confirmed"] = 0
        self.assertEqual(decide(slices(rows))[0]["decision"], "indeterminate")
        part = [rows[0],rows[7]]
        other = [dict(r, confirmed=0) for r in reversed(part)]
        self.assertEqual(pair(other,part,"confirmed")["losses"], 2)
        with self.assertRaises(ValueError):
            pair(other[:1],part,"confirmed")

    def test_historical_counts(self):
        records = inventory()
        self.assertEqual(len(records),3612)
        self.assertEqual(Counter(r["status"] for r in records)["reused"],420)
        self.assertEqual(sum(r["status"]=="extended" for r in records),252)
        self.assertEqual(sum(x["checked"] for x in check_history(records)),1981)
        self.assertEqual(Counter(r["task"] for r in screen(records)),{"translate":58,"long":32})


if __name__ == "__main__":
    unittest.main()
