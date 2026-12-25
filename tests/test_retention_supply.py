"""F17 lexical screens and reference coverage, without the training files."""
from collections import Counter
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from retention_supply import categories, references, selected
from retention_sources import inventory
from retention_checks import prompt


class SupplyChecks(unittest.TestCase):
    def test_known_translations_and_notices(self):
        full, headers = references()
        self.assertEqual((len(full),len(headers)),(420,3))
        counts = Counter()
        for r in inventory():
            if r["arm"] != "A" or r["status"] in ("reused","extended"):
                continue
            q = prompt(r)
            self.assertTrue(selected(q))
            tags = categories(q,r.get("reference",""))
            counts.update(tags)
            if r["task"] == "translate":
                for suffix in ("_explicit_keep","_shared"):
                    self.assertIn("translate_"+r["lang"]+suffix, tags)
            else:
                self.assertIn("notice_date_capacity", tags)
                self.assertEqual("notice_with_preparation" in tags,r.get("facts",3)==3)
        self.assertEqual((counts["translation"],counts["notice"],counts["notice_with_preparation"]),
                         (260,160,136))

    def test_words_cannot_establish_target_quality(self):
        q = "Translate into Chinese. Keep names and digits. Ada bought 21 pens."
        self.assertIn("translate_zh_shared", categories(q,"Ada借了21支笔。"))
        self.assertIn("translate_zh_shared", categories(q,q))
        for bad in ("Ada买了121支笔。","AdaX买了21支笔。","ada 21"):
            self.assertNotIn("translate_zh_shared", categories(q,bad))
        mixed = categories("Translate into English or into Chinese.", "")
        self.assertIn("translate_ambiguous", mixed)
        self.assertNotIn("translate_en",mixed)

    def test_notice_conditions(self):
        self.assertEqual(categories("Do you notice that?", ""), ["notice"])
        self.assertNotIn("notice_date_capacity", categories("请写通知，日期为6月2日。", ""))
        self.assertNotIn("notice_with_deadline", categories("请写通知，6月2日举行，限30人。", ""))
        self.assertNotIn("notice_with_preparation",
                         categories("请写通知。6月2日举行，限30人，5月30日截止。", ""))
        self.assertFalse(selected("Copy the text."))
        self.assertFalse(categories("Copy the text.","Translate into English."))


if __name__=="__main__":
    unittest.main()
