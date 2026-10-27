"""Decision 73: report-only DeepSeek review (tools/deepseek_review.py).

* the worked-example outputs in content_review.v1 and v2 match the schema and their ids exist in the example input;
* the example words are not pilot words of any target;
* batches keep the senses of a word together, one target language per batch;
* the system message is the same for every batch (DeepSeek prefix cache)."""

import json
import re
import sys
import unittest

from wabeely.config import PROJECT_ROOT
from wabeely.llm.prompts import load_prompt
from wabeely.llm.schema import validate
from wabeely.llm.schemas import schema_for

sys.path.insert(0, str(PROJECT_ROOT / "tools"))
import deepseek_review as dr  # noqa: E402

PROMPTS = [load_prompt(PROJECT_ROOT / "prompts", "content_review", v) for v in ("v1", "v2")]   # v2: meaning only
PROMPT = PROMPTS[-1]


def row(lang, wid, sid):
    return {"lang": lang, "word_id": wid, "entry": {"id": sid, "word": f"w{wid}", "translations": {"en": ["x"]}}}


class ContentReviewPrompt(unittest.TestCase):
    def test_example_outputs_match_schema(self):
        for prompt in PROMPTS:
            schema = schema_for("content_review", prompt.version)
            inputs = re.findall(r"^Input .*?:\n(\[.*?\])\nOutput:\n(\{.*?\n\]\})", prompt.system, re.S | re.M)
            self.assertEqual(len(inputs), 3, prompt.id)
            for inp, out in inputs:
                entries, parsed = json.loads(inp), json.loads(out)
                validate(parsed, schema)
                ids = {e["id"] for e in entries}
                self.assertTrue(all(i["id"] in ids for i in parsed["issues"]))

    def test_example_words_not_in_pilot_lists(self):
        words = {w for p in PROMPTS for w in re.findall(r'"word": "([^"]+)"', p.system)}
        pilot = set()
        for f in (PROJECT_ROOT / "data" / "pilot").glob("pilot_words*.txt"):
            for line in f.read_text(encoding="utf-8").splitlines():
                w = line.split("#")[0].strip()
                if w:
                    pilot.add(w.lower())
        self.assertFalse({w.lower() for w in words} & pilot)


class Batching(unittest.TestCase):
    def test_words_stay_together(self):
        rows = [row("de", 1, 1), row("de", 1, 2), row("de", 2, 3), row("de", 2, 4), row("de", 2, 5),
                row("en", 3, 6)]
        batches = dr.make_batches(rows, 3)
        self.assertEqual([[r["entry"]["id"] for r in b["rows"]] for b in batches], [[1, 2], [3, 4, 5], [6]])
        self.assertEqual([b["lang"] for b in batches], ["de", "de", "en"])
        self.assertEqual([b["no"] for b in batches], [1, 2, 3])

    def test_pilot_equal_share_whole_words(self):
        rows = [row(lang, wid, wid * 10 + k) for lang in ("en", "tr") for wid in range(1, 30) for k in range(2)]
        for i, r in enumerate(rows):
            r["word_id"] = r["word_id"] + (100 if r["lang"] == "tr" else 0)
        picked = dr.pick_pilot(rows, 10, seed=1)
        self.assertEqual(sum(r["lang"] == "en" for r in picked), 6)
        self.assertEqual(sum(r["lang"] == "tr" for r in picked), 6)
        self.assertEqual(dr.pick_pilot(rows, 10, seed=1), picked)

    def test_system_message_is_constant(self):
        a = PROMPT.render(dr.variables({"lang": "de", "rows": [row("de", 1, 1)]}))
        b = PROMPT.render(dr.variables({"lang": "tr", "rows": [row("tr", 2, 2), row("tr", 2, 3)]}))
        self.assertEqual(a[0]["content"], b[0]["content"])
        self.assertNotEqual(a[1]["content"], b[1]["content"])


if __name__ == "__main__":
    unittest.main()
