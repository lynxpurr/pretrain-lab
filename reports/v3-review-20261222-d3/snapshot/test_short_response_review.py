"""D3 synthetic controls. Run without private data or a GPU."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from short_response_review import (anonymous, check_sheet, join, read_csv, record, uid,
                                   validate_decisions, validate_label, write_csv)


def sample(answer, field="day", stop="im_end", arm="A"):
    event = field not in ("name","code")
    values = (dict(day="17",deadline="4",capacity="36") if event
              else dict(name="Lina",code="009701"))
    content = (f"展览11月17日举行，11月4日截止报名，限36人。\n查询{field}" if event
               else f"Name=Lina, Code=009701\nOutput only the {field}.")
    c = dict(task="event" if event else "person", unit=1, lang="zh",form="facts",
             case_id="test-1-"+field, field=field, values=values,messages=[dict(role="user",content=content)])
    raw = dict(**c,answer=answer,stop=stop,answer_tokens=64 if stop=="length" else 8)
    ended = stop!="length"
    exact = ended and answer.strip()==values[field]
    other = ended and not exact and answer.strip() in values.values()
    swap = other and field in ("day","deadline") and answer.strip() in ("4","17")
    grade = dict(arm=arm,case_id=c["case_id"],exact=exact,ended=ended,other=other,swapped=swap)
    return c,raw,grade


def row(*args,**kwargs):
    return record("A",*sample(*args,**kwargs))


def label(r,d,flags=""):
    return dict(uid=r["uid"],diagnosis=d,reason="fixture",flags=flags)


class ReviewControls(unittest.TestCase):
    def test_number_predicate(self):
        c=dict(task="instruction",variant="number",number=23,name="Maya",source_id="b",unit="1",
               pool="new",case_id="b-number",messages=[dict(role="user",content="Give only the digits.\nMaya built 23 boats.")])
        def candidate(text):
            return record("A",c,dict(case_id="b-number",answer=text,answer_tokens=9,stop="im_end",
                                     marks={"exact":0,"ended":1}))
        statement=candidate("The number of boats Maya built is 23.")
        validate_label(statement,label(statement,"explicit_correct","subject"))
        for text in ["Maya, 23", "Maya built 23 boats. The number is 23.", "The number of boats Maya built is 123."]:
            bad=candidate(text)
            with self.assertRaises(ValueError):
                validate_label(bad,label(bad,"explicit_correct","subject"))

    def test_inherited(self):
        for r,d in [(row(" 17 "),"strict"),(row("17",stop="length"),"cut"),
                    (row("4"),"other_field"),(row("009701","name"),"other_field")]:
            self.assertEqual(join([r],[])[0]["diagnosis"],d)
            with self.assertRaises(ValueError):
                validate_decisions([r],[label(r,"explicit_correct")])

    def test_semantic_boundaries(self):
        fixtures=[
            (row("答案是17日。"),"explicit_correct",""),
            (row("11月17日举行。"),"explicit_correct","extractive"),
            (row("报名截止到11月4日。","deadline"),"explicit_correct",""),
            (row("最多36人。","capacity"),"explicit_correct",""),
            (row("The name is Lina.","name"),"explicit_correct",""),
            (row("Code: 009701","code"),"explicit_correct",""),
            (row("Name=Lina, Code=009701","name"),"echo",""),
            (row("查询day"),"echo",""),
            (row("Lina or 009701","name"),"multi",""),
            (row("11月17日或11月4日"),"multi",""),
            (row("11月17日截止报名。"),"other_field","as_deadline"),
            (row("报名日为4日。"),"other_field","as_deadline"),
            (row("答案是117。"),"wrong_value",""),
            (row("Code: 9701","code"),"wrong_value",""),
            (row("36公斤","capacity"),"unsupported",""),
            (row("17日举行，免费入场。"),"unsupported",""),
            (row("11月17日举行，地点为展厅。"),"unsupported",""),
            (row("抱歉，无法确认。"),"unresolved",""),
            (row(""),"unresolved",""),
        ]
        for r,d,flags in fixtures:
            with self.subTest(d=d,answer=r["answer"]):
                result = join([r],[label(r,d,flags)])[0]
                self.assertEqual((result["diagnosis"],result["clear"]),(d,int(d=="explicit_correct")))
                self.assertEqual(result["conservative"],int(d=="explicit_correct" and not flags))
                if d!="explicit_correct":
                    with self.assertRaises(ValueError):
                        validate_label(r,label(r,"explicit_correct"))

    def test_joins(self):
        c,r,g=sample("17")
        for altered in (dict(r,case_id="other"), dict(r,stop="length"), dict(r,answer="4"),
                        dict(r,messages=[]), dict(r,field="capacity")):
            with self.assertRaises(ValueError):
                record("A",c,altered,g)
        with self.assertRaises(ValueError):
            record("A",c,r,dict(g,arm="S2_43"))
        with self.assertRaises(ValueError):
            record("A",c,r,dict(g,exact=0))

    def test_identity_and_anonymity(self):
        r=row("17日")
        repeat=record("S2_43",*sample("17日",arm="S2_43"))
        entries=anonymous([r,repeat])
        self.assertEqual(len(entries),1)
        self.assertEqual(set(entries[0]),{"uid","task","field","question","target","answer","stop"})
        self.assertNotEqual(row("17日 ")["uid"],r["uid"])
        self.assertNotEqual(row("17日",stop="eos")["uid"],r["uid"])
        self.assertNotEqual(uid([dict(role="user",content="x")],"17日","im_end"),r["uid"])
        with self.assertRaises(ValueError):
            anonymous([r,dict(repeat,target="18")])
        for k in ("answer","question","stop","uid"):
            with self.assertRaises(ValueError):
                check_sheet([r],[{**entries[0],k:"changed"}])
        decision=label(r,"explicit_correct")
        self.assertEqual(len(join([r,repeat],[decision])),2)
        for labels in ([],[decision,decision],[dict(decision,uid="foreign")],[dict(decision,reason="")],
                       [dict(decision,diagnosis="strict")],[dict(decision,arm="A")],[label(r,"other_field")]):
            with self.assertRaises(ValueError):
                validate_decisions([r],labels)

    def test_multiline_preservation(self):
        r=row(' 第一行\n"two", three\r\n ')
        with TemporaryDirectory() as d:
            path=Path(d)/"anonymous.csv"
            write_csv(path,anonymous([r]))
            check_sheet([r],read_csv(path))
            with self.assertRaises(FileExistsError):
                write_csv(path,anonymous([r]))


if __name__=="__main__":
    unittest.main()
