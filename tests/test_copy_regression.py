"""Exercise the two-file F15 copy regression reader without model dependencies."""
import csv
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from copy_regression import F13, d1, run


def paths(arm):
    return d1.D1/"raw"/(arm+"-keep.jsonl"), F13/"raw"/(arm+".jsonl")


def sheet(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


class PairedChecks(unittest.TestCase):
    def test_s0_identity(self):
        for seed in (42,43,44):
            result = run(*paths(f"S0_{seed}"), seed)
            self.assertEqual(result["ac5"], "indeterminate")
            self.assertEqual({k:v["n"] for k,v in result["d1"]["pools"].items()}, d1.SIZES)
            for part in [*result["d1"]["pools"].values(), *result["f13"]["by_order"].values()]:
                self.assertTrue(all(v == 0 for k,v in part.items() if k.endswith(("_gain","_loss"))))
                self.assertEqual(part["exact_to_missing"], 0)

    def test_three_pairs(self):
        old = sheet(d1.F12/"tables/pairs.csv")
        pairs = sheet(F13/"comparison/paired.csv")
        totals = sheet(F13/"comparison/summary.csv")
        continued = sheet(F13/"posthoc/turnover.csv")
        for seed in (42,43,44):
            arm = f"S2_{seed}"
            result = run(*paths(arm),seed)
            for suite, n in (("d1", 3), ("f13", 7)):
                watch = result[suite]["known_cases"]
                self.assertEqual(len(watch), n)
                self.assertTrue(all(m["number"] and not m["name"] for m in watch.values()))
            for pool, values in result["d1"]["pools"].items():
                ref, = [r for r in old if r["pool"] == pool and r["seed"] == str(seed)]
                self.assertEqual(values["exact_to_missing"], int(ref["exact_to_missing"]))
            for order, values in result["f13"]["by_order"].items():
                pair, = [r for r in pairs if r["arm"] == arm and r["order"] == order]
                total, = [r for r in totals if r["arm"] == arm and r["order"] == order]
                for field in ("exact_to_missing", "name_gain", "name_loss", "n"):
                    self.assertEqual(values[field], int(pair[field]))
                for field in ("exact", "name", "number", "ended", "continued", "groups"):
                    key = "groups" if field == "groups" else "candidate_"+field
                    self.assertEqual(values[key], int(total[field]))
                self.assertEqual(values["candidate_full_groups"], int(total["full"]))
                self.assertEqual(values["exact_gain"], int(pair["gained"]))
                self.assertEqual(values["exact_loss"], int(pair["lost"]))
            check, = [r for r in continued if r["seed"] == str(seed)]
            self.assertEqual(result["f13"]["by_order"]["all"]["gain_after_continued"],
                             int(check["gain_after_continued"]))

    def test_mismatched_files(self):
        keep, pilot = paths("S2_42")
        with self.assertRaises(ValueError):
            run(keep, pilot, 43)
        with self.assertRaises(ValueError):
            run(keep, paths("S0_42")[1], 42)
        with self.assertRaises(ValueError):
            run(keep, paths("S2_44")[1], 42)

    def test_candidate_integrity_and_rescoring(self):
        keep, pilot = paths("S2_42")
        meta = json.loads(pilot.with_suffix(".json").read_text())
        rows = d1.load_rows(pilot)
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"candidate.jsonl"

            def recompute(data, **updates):
                path.write_text("".join(json.dumps(r)+"\n" for r in data))
                saved = dict(meta, outputs=d1.digest(path))
                saved.update(updates)
                path.with_suffix(".json").write_text(json.dumps(saved))
                return run(keep, path, 42)["f13"]["by_order"]

            for data in (rows[:-1], rows+[rows[0]], rows[::-1],
                         [dict(rows[0], stop="invalid"), *rows[1:]],
                         [dict(rows[0], prompt_tokens=0), *rows[1:]]):
                with self.assertRaises(ValueError):
                    recompute(data)
            for change in (dict(seed=43), dict(outputs="b"*64), dict(sha256="d"*64),
                           dict(cases="c"*64), dict(limit=128), dict(system=True)):
                with self.assertRaises(ValueError):
                    recompute(rows, **change)
            stale = [dict(r, marks={"exact": 0}) for r in rows]
            self.assertEqual(recompute(stale), run(keep, pilot, 42)["f13"]["by_order"])


if __name__ == "__main__":
    unittest.main()
