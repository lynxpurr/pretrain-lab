"""F18 primary stratum assignment and separate supplemental rules."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from quality_frame import stratum
from quality_delta import cues


class FrameTests(unittest.TestCase):
    def test_cues_precedence(self):
        self.assertEqual(stratum("Translate Ada bought 17 apples into Chinese."),("zh_slots",1,0))
        self.assertEqual(stratum("翻译成英文。"),("en",1,0))
        self.assertEqual(stratum("翻译为德语。"),("unclear",1,0))
        self.assertEqual(stratum("请翻译这份活动通知，并写一份通知。"),("overlap",1,1))
        self.assertEqual(stratum("翻译成英文，保留姓名和数字。"),("edge",1,0))
        self.assertEqual(stratum("请写一个通知。"),("notice_write",0,1))
        self.assertEqual(stratum("收到通知了吗？"),("notice_word",0,0))
        self.assertEqual(stratum("5月2日有30人参加比赛。"),("date_capacity",0,0))
        self.assertEqual(stratum("Solve 1 + 1"),("random",0,0))

    def test_supplements_do_not_change_f17(self):
        self.assertEqual(cues("请做汉译英：早上好。"),["translation_delta"])
        self.assertEqual(cues("请做中译英：早上好。"),[])
        self.assertEqual(cues("请写一封校庆邀请函。"),["invitation_delta"])
        self.assertEqual(cues("请写一份校庆通知和邀请函。"),[])
        self.assertEqual(cues("将下面的英文句子翻译成中文。"),["missing_hint"])
        self.assertEqual(cues("将下面的英文句子翻译成中文：Hi."),[])
        self.assertEqual(cues("如何编译这个源文件？"),[])


if __name__ == "__main__":
    unittest.main()
