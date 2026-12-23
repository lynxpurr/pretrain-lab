"""Independent retention prompts with explicit facts. No external facts are required."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from short_cases import save_rows


EVENTS = [
    ("合唱排练","choir rehearsal"),("拼图比赛","puzzle contest"),("植物讲座","botany talk"),
    ("版画课","printmaking class"),("棋友会","chess meetup"),("阅读分享","reading circle"),
    ("摄影展","photography exhibition"),("布偶工坊","puppet workshop"),("天文讲座","astronomy talk"),
    ("动漫展","comics fair"),("插花课","flower arranging class"),("陶笛演奏","ocarina recital"),
    ("跳绳比赛","jump rope contest"),("编织课","knitting class"),("诗歌朗诵","poetry reading"),
    ("茶艺体验","tea ceremony"),("书画展","calligraphy exhibition"),("地理讲座","geography lecture"),
    ("戏剧排练","drama rehearsal"),("茶话会","social gathering"),
]
# Paired meanings are used in one direction only. No reverse-translation duplicates.
TRANSLATIONS = [
    ("{p}借了{n}本关于月亮的书。","{p} borrowed {n} books about the moon."),
    ("{p}今天没有卖出那{n}张票。","{p} did not sell those {n} tickets today."),
    ("{p}昨天烤了{n}个面包。","{p} baked {n} loaves of bread yesterday."),
    ("{p}还没有检查那{n}把椅子。","{p} has not checked those {n} chairs yet."),
    ("{p}将在周五送出{n}张卡片。","{p} will send out {n} cards on Friday."),
    ("{p}没有把那{n}个箱子搬到楼上。","{p} did not move those {n} boxes upstairs."),
    ("{p}在花园里看到了{n}只蝴蝶。","{p} saw {n} butterflies in the garden."),
    ("{p}明天不会带那{n}把雨伞。","{p} will not bring those {n} umbrellas tomorrow."),
    ("{p}在河边捡到了{n}块石头。","{p} picked up {n} stones by the river."),
    ("{p}没有吃那{n}个橙子。","{p} did not eat those {n} oranges."),
    ("{p}在客厅里挂了{n}幅画。","{p} hung {n} pictures in the living room."),
    ("{p}昨晚没有打那{n}个电话。","{p} did not make those {n} calls last night."),
    ("{p}每周要写{n}封信。","{p} writes {n} letters every week."),
    ("{p}没有听完这{n}首歌。","{p} did not finish listening to these {n} songs."),
    ("{p}昨天收到了{n}个包裹。","{p} received {n} parcels yesterday."),
    ("{p}没有换掉那{n}扇窗户。","{p} did not replace those {n} windows."),
    ("{p}打算种{n}棵梨树。","{p} plans to plant {n} pear trees."),
    ("{p}没有带走那{n}把钥匙。","{p} did not take those {n} keys away."),
    ("{p}在厨房准备了{n}份午餐。","{p} prepared {n} lunches in the kitchen."),
    ("{p}周一没有打印那{n}份报告。","{p} did not print those {n} reports on Monday."),
]


def guards():
    rows=[]
    for i,event in enumerate(EVENTS):
        for j,lang in enumerate(("zh","en")):
            name = event[j]
            day,count,deadline = 6+i,31+2*i+j,3+i
            if lang=="zh":
                prompt=(f"为{name}写一则给参加者的通知。活动在6月{day}日举行，限{count}人，"
                        f"6月{deadline}日截止报名。请写三到五句，说明这三项信息并给出一条准备建议。")
            else:
                prompt=(f"Write a notice for a {name} on May {day} with {count} places. "
                        f"Registration closes on May {deadline}. Include all three facts and one tip "
                        "for participants in three to five sentences.")
            rows.append(dict(case_id=f"long-{lang}-{i:02d}",task="long",lang=lang,
                             messages=[dict(role="user",content=prompt)],event=name,
                             month=6-j, day=day,capacity=count,deadline=deadline))
    people="Ira Hana Remy Ken Yuri Asha Joel Marco Tia Finn Yuki Lila Juan Mira Hugo Zane Zara Tom Luna Gabe".split()
    for i,pair in enumerate(TRANSLATIONS):
        for j in range(4):
            dest = "en" if i%4<2 else "zh"
            person=people[(i+5*j)%20]
            number=14+4*i+j
            src,ref=[v.format(p=person,n=number) for v in (pair if dest=="en" else pair[::-1])]
            pre=("将下句译成英文，只给译文，保留人名和数字原样。" if dest=="en" else
                 "Translate this into Chinese. Keep the name and digits unchanged. Give only the translation.")
            rows.append(dict(case_id=f"tr-{dest}-{i:02d}-{j}",task="translate",lang=dest,
                             messages=[dict(role="user",content=pre+"\n"+src)],source=src,
                             reference=ref,name=person,number=number,negative=bool(i%2)))
    return rows


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("dest",type=Path)
    save_rows(p.parse_args().dest,guards())
