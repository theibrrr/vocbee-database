"""Decision 98: tools/review/collect_dictionary_review.py splits Sol's fixes into apply / hold / missing."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "review"))
import collect_dictionary_review as cdr  # noqa: E402


def fix(key, field, value="x"):
    return {"key": key, "field": field, "new_value": value, "alternatives": [], "form_used": "", "severity": "error",
            "reason": "r"}


class Collect(unittest.TestCase):
    def test_split(self):
        work = Path(tempfile.mkdtemp())
        d = work / "tr"
        (d / "batches").mkdir(parents=True)
        (d / "batches" / "batch_001.txt").write_text("x", encoding="utf-8")
        (d / "entries.json").write_text(json.dumps({"a:s": {}, "b:s": {}}), encoding="utf-8")
        (d / "results_sol_medium_v2").mkdir()
        (d / "results_luna_medium_v1").mkdir()
        sol = {"fixes": [fix("a:s", "definition"), fix("a:s", "translation_en"), fix("b:s", "drop_sense", ""),
                         fix("b:s", "headword", "y"), fix("a:s", "missing_sense", "noun, A1: x"),
                         fix("a:s", "game_eligible", "true"), fix("zz:s", "definition")],
               "note_decisions": [{"key": "a:s", "field": "cefr", "verdict": "reject", "reason": "no"},
                                  {"key": "a:s", "field": "definition", "verdict": "accept", "reason": "ok"}]}
        (d / "results_sol_medium_v2" / "batch_001.review.json").write_text(json.dumps(sol), encoding="utf-8")
        (d / "results_luna_medium_v1" / "batch_001.review.json").write_text(
            json.dumps({"fixes": [fix("a:s", "cefr", "B2"), fix("a:s", "definition")]}), encoding="utf-8")
        out = work / "out"
        s = cdr.collect(work, out)["tr"]
        self.assertEqual((s["apply"], s["hold"], s["missing_sense"]), (2, 2, 1))
        self.assertEqual(s["skipped"], {"game_eligible true": 1, "unknown key": 1})
        applied = [json.loads(x) for x in (out / "tr_apply.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual({x["field"] for x in applied}, {"definition", "translation_en"})
        self.assertTrue(all(x["source"] == cdr.SOURCE for x in applied))
        rej = [json.loads(x) for x in (out / "tr_rejected_notes.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([r["luna"]["field"] for r in rej], ["cefr"])


if __name__ == "__main__":
    unittest.main()
