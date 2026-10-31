"""Decision 91: tools/native_pilot.py — entry text, answer parsing, checks of an answer, estimate (no API)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import native_pilot as np_  # noqa: E402

IT = dict(target="de", sense_id=1, lemma="Lampe", sense_key="light_device", pos="noun", cefr="A1",
          gloss_en="a device that gives light", definition="ein Gerät, das in der Nacht Licht gibt",
          example="Mach bitte die Lampe im Flur aus.", natives={"en": ["lamp"], "tr": ["lamba", "abajur"]})


class NativePilot(unittest.TestCase):
    def test_quality_flags_are_versioned_and_schema_is_not_mutated(self):
        def flags(schema):
            return schema["properties"]["entries"]["items"]["properties"]["natives"]["items"]["properties"]["flag"]["enum"]
        original = np_.schema_for_version("v6")
        v7 = np_.schema_for_version("v7")
        self.assertEqual(flags(original), np_.FLAGS)
        self.assertIn("quality_grammar", flags(v7))
        self.assertEqual(flags(np_.schema_for_version("v8")), flags(v7))
        self.assertEqual(flags(np_.SCHEMA), np_.FLAGS)
        flags(v7).append("local_change")
        self.assertNotIn("local_change", flags(np_.schema_for_version("v7")))

    def test_quality_doubt_stays_in_review_queue_after_second_opinion(self):
        r = dict(key="k",lang="tr",out=dict(definition="text",reason="The collocation may be unnatural."),
                 problems=[],flag="quality_naturalness")
        second = dict(r,out=dict(definition="another text",reason=""),flag="")
        got=np_.choose_records({"k#tr":r},[{"k#tr":second}])
        self.assertEqual(got["k#tr"]["flag"],"quality_naturalness")
        self.assertIn("collocation",got["k#tr"]["reason"])

    def test_entry_text_matches_prompt_format(self):
        t = np_.entry_text(IT)
        self.assertTrue(t.startswith("[Lampe:light_device] Lampe (noun, A1)\n"))
        self.assertIn("\nen: lamp\n", t)
        self.assertTrue(t.endswith("tr: lamba | alternatives: abajur"))
        system, user = np_.messages(t)
        self.assertIn("learner's-dictionary entries", system)
        self.assertEqual(user, t)
        self.assertNotIn("{{", system)
        # v3 (decision 93): the other senses of the word, as in content_generate
        t3 = np_.entry_text(dict(IT, other_senses=["lamp_bulb — a glass bulb that gives light"]))
        self.assertIn("\nother senses (do not describe these): lamp_bulb — a glass bulb that gives light\n", t3)
        system3, _ = np_.messages(t3, "v3")
        self.assertIn("Language style", system3)
        self.assertNotIn("{{", system3)

    def test_answer_parsing_and_checks(self):
        result = {"entries": [{"key": "Lampe:light_device", "natives": [
            {"lang": "en", "definition": "A device that gives light.", "example": "Please turn off the lamp in the hall.",
             "form_used": "lamp", "flag": "", "reason": ""},
            {"lang": "tr", "definition": "ışık veren lamba", "example": "Koridordaki ışığı kapat lütfen.",
             "form_used": "ışığı", "flag": "", "reason": ""}]}]}
        got = np_.by_key(result, "de")
        self.assertEqual(set(got), {("de/Lampe:light_device", "en"), ("de/Lampe:light_device", "tr")})
        self.assertEqual(np_.check_record(IT, "en", got[("de/Lampe:light_device", "en")]), [])
        p = np_.check_record(IT, "tr", got[("de/Lampe:light_device", "tr")])
        self.assertTrue(any("'lamba'" in x for x in p))            # the definition leaks the equivalent
        self.assertTrue(any("primary equivalent" in x for x in p))  # the example has no equivalent
        self.assertEqual(np_.check_record(IT, "tr", None), ["missing in the answer"])

    def test_estimate_reads_cache_after_first_call(self):
        m = {"pricing": {"input": 1.0, "cached_input": 0.1, "output": 10.0}}
        jobs = [("b1", "s" * 3500, "[a] x"), ("b2", "s" * 3500, "[a] x\n[b] y")]
        cost, tot = np_.estimate(m, jobs, "low")
        self.assertEqual(tot["cached"], 1000)                         # the second call reads the system message
        self.assertEqual(tot["output"], 3 * 4 * np_.EST_OUT_PER_NATIVE + 2 * np_.EST_REASONING["low"])
        self.assertGreater(cost, 0)

    def test_choose_records(self):
        """Decision 95: the base text unless it fails or is flagged; a passing second opinion replaces it; flags stay."""
        def rec(text, problems=(), flag="", reason=""):
            return {"key": "k", "lang": "tr", "out": {"definition": text, "reason": reason}, "problems": list(problems),
                    "flag": flag}
        base = {"ok": rec("a"), "bad": rec("b", ["x"]), "flagged": rec("c", flag="ambiguous", reason="primary?"),
                "lost": rec("d", ["x"])}
        second = {"bad": rec("b2"), "flagged": rec("c2"), "lost": rec("d2", ["y"])}
        got = np_.choose_records(base, [second])
        self.assertEqual(got["ok"]["out"]["definition"], "a")
        self.assertEqual((got["bad"]["out"]["definition"], got["bad"]["flag"]), ("b2", ""))
        self.assertEqual((got["flagged"]["out"]["definition"], got["flagged"]["flag"], got["flagged"]["reason"]),
                         ("c2", "ambiguous", "primary?"))          # Claude still reads it
        self.assertNotIn("lost", got)                               # fails everywhere: not written


if __name__ == "__main__":
    unittest.main()
