"""Offline regression against the small archived d1 and F12 tables."""
import csv
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from short_copy_regression import D1, F12, digest, load_rows, run, score

RAW = D1 / "raw"


def read_csv(name):
    with (F12 / "tables" / name).open(newline="") as f:
        return list(csv.DictReader(f))


class CopyTests(unittest.TestCase):
    def test_archived_pairs(self):
        pairs = read_csv("pairs.csv")
        counts = read_csv("counts.csv")
        for seed in (42, 43, 44):
            report = run(RAW / f"S2_{seed}-keep.jsonl", seed)
            for pool, row in report["pools"].items():
                ref, = [r for r in pairs if r["pool"] == pool and r["seed"] == str(seed)]
                for field in ("n", "exact_to_missing", "name_gain", "name_loss", "exact_gain", "exact_loss"):
                    column = {"exact_gain": "gain", "exact_loss": "loss"}.get(field, field)
                    self.assertEqual(row[field], int(ref[column]))
                for arm, prefix in ((f"S0_{seed}", "s0_"), (f"S2_{seed}", "candidate_")):
                    expected, = [r for r in counts if r["pool"] == pool and r["arm"] == arm
                                 and r["variant"] == "copy"]
                    for k in ("name", "ended", "number", "exact"):
                        self.assertEqual(row[prefix + k], int(expected[k]))
            self.assertEqual(len(report["known_cases"]), 3)
            for example in report["known_cases"].values():
                self.assertEqual(example, dict(ended=1, name=0, exact=0, number=1))

    def test_identity_and_reference(self):
        for seed in (42, 43, 44):
            for counts in run(RAW / f"S0_{seed}-keep.jsonl", seed)["pools"].values():
                for k in counts:
                    if k.endswith(("_loss", "_gain")) or k == "exact_to_missing":
                        self.assertEqual(counts[k], 0)
        report = run(RAW / "A-keep.jsonl", 42)
        self.assertTrue(all(r["exact"] for r in report["known_cases"].values()))
        with self.assertRaisesRegex(ValueError, "seed"):
            run(RAW / "S2_43-keep.jsonl", 42)

    def test_protocol_and_input_changes(self):
        source = RAW / "S2_42-keep.jsonl"
        meta = json.loads(source.with_suffix(".json").read_text())
        rows = load_rows(source)
        with TemporaryDirectory() as tmp:
            candidate = Path(tmp) / "copy.jsonl"

            def check(data, **changes):
                candidate.write_text("".join(json.dumps(r) + "\n" for r in data))
                info = dict(meta, outputs=digest(candidate))
                info.update(changes)
                candidate.with_suffix(".json").write_text(json.dumps(info))
                return run(candidate, 42)

            for data in (rows[:-1], rows + rows[:1], [rows[1], rows[0], *rows[2:]]):
                with self.assertRaises(ValueError):
                    check(data)
            for args in (dict(greedy=False), dict(outputs="0" * 64), dict(cases="f" * 64),
                         dict(seed=43), dict(stop_ids=[2]), dict(precision="bf16")):
                with self.assertRaises(ValueError):
                    check(rows, **args)
            for change in (dict(stop="bad"), dict(stop="length", answer_tokens=1),
                           dict(prompt_tokens=0), dict(answer_tokens=65)):
                with self.assertRaises(ValueError):
                    check([dict(rows[0], **change), *rows[1:]])
            stale = check([dict(r, marks={"exact": 1}) for r in rows])
            self.assertEqual(stale["pools"], run(source, 42)["pools"])

    def test_exact_mark_strict(self):
        case = dict(source="Ana has 17 bags.", name="Ana", number=17)
        self.assertEqual(score(case, dict(answer="ana 117", stop="eos")),
                         dict(exact=0, ended=1, name=0, number=0))
        self.assertFalse(score(case, dict(answer=case["source"], stop="length"))["exact"])
        self.assertTrue(score(case, dict(answer=" " + case["source"], stop="im_end"))["exact"])


if __name__ == "__main__":
    unittest.main()
