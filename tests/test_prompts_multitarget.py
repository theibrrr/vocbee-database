"""Decision 62 (task 2 / G4): language-parameterised prompt versions.

* every new prompt renders for every target × native pair, with no missing or left-over placeholder;
* the OLD prompt versions (English target) render byte-identical whether or not the new variables are passed,
  so the LLM cache key of pipeline_v2.db does not change;
* the example outputs in the prompts match their schemas;
* gender rules and the "unknown" part of speech."""

import json
import unittest

from vocbee import prompt_vars
from vocbee.config import PROJECT_ROOT, load_config
from vocbee.lang import load_language
from vocbee.llm.prompts import load_prompt
from vocbee.llm.schema import validate
from vocbee.llm.schemas import schema_for
from vocbee.stages.common import lang_name

PROMPTS = PROJECT_ROOT / "prompts"
NEW = {"senses_propose": "v6", "senses_vote": "v6", "content_generate": "v4", "content_audit": "v4",
       "content_arbiter": "v4", "translate": "v4", "translate_check": "v5", "translate_arbiter": "v4"}
OLD = {"senses_propose": "v5", "senses_vote": "v4", "content_generate": "v3", "content_audit": "v3",
       "content_arbiter": "v3", "translate": "v3", "translate_check": "v4", "translate_arbiter": "v3"}
TARGETS = ["tr", "de", "es", "fr"]

STAGE_VARS = {  # what the stages add on top of the language variables
    "lemma": "Wort", "pos": "noun", "pos_list": "noun (A1)", "max_senses": "4", "sense_key": "thing_object",
    "gloss": "an object", "cefr": "A1", "other_senses": [], "candidates": [], "feedback": "",
    "definition": "etwas", "example": "Das ist ein Wort.", "gender": "n", "own": "x", "proposed": "y",
    "a": "x", "b": "y", "checks": {}, "list_a": [], "list_b": [],
}


def variables(target: str, native: str) -> dict:
    cfg = load_config(target=target)
    t = load_language(target)
    fp = cfg.raw["senses"]["fingerprint_langs"]
    pl = [{"pos": "noun", "source_cefr": "A1"}]
    return {**STAGE_VARS, **prompt_vars.target_vars(t, fp), "pos_rule": prompt_vars.pos_rule(pl),
            "target_lang_name": lang_name(target),
            **prompt_vars.native_vars(t, load_language(native)), "native_lang_name": lang_name(native)}


class NewPromptsRender(unittest.TestCase):
    def test_every_pair_renders(self):
        for target in TARGETS:
            natives = load_config(target=target).native_langs
            self.assertEqual(len(natives), 4)
            for native in natives:
                v = variables(target, native)
                for name, ver in NEW.items():
                    with self.subTest(target=target, native=native, prompt=f"{name}.{ver}"):
                        msgs = load_prompt(PROMPTS, name, ver).render(v)
                        text = msgs[0]["content"] + msgs[1]["content"]
                        self.assertNotIn("{{", text)
                        self.assertIn(lang_name(target), text)

    def test_targets_use_new_versions_english_keeps_old(self):
        for target in TARGETS:
            self.assertEqual({k: load_config(target=target).raw["prompts"][k] for k in NEW}, NEW)
        for t in (None, "en"):
            self.assertEqual({k: load_config(target=t).raw["prompts"][k] for k in OLD}, OLD)

    def test_fingerprint_excludes_the_target_language(self):
        v = variables("de", "en")
        langs = [f["lang"] for s in json.loads(v["example_output"])["senses"] for f in s["fingerprint"]]
        self.assertNotIn("de", langs)
        self.assertEqual(set(langs), {"en", "tr", "es", "fr"})
        self.assertEqual(v["fingerprint_langs_text"], "English (en), Turkish (tr), Spanish (es) and French (fr)")

    def test_translation_example_uses_the_native_word(self):
        self.assertEqual(json.loads(variables("de", "tr")["translate_example"])["translation"], "banka")
        self.assertEqual(json.loads(variables("tr", "fr")["translate_example"])["translation"], "visage")


class OldPromptsUnchanged(unittest.TestCase):
    """The English target keeps v5/v4/v3: the extra variables must not change the rendered text (cache key)."""

    def test_render_is_identical(self):
        full = variables("tr", "de")
        full["target_lang_name"], full["native_lang_name"] = "English", "Turkish"
        old_keys = set(STAGE_VARS) | {"target_lang_name", "native_lang_name"}
        minimal = {k: v for k, v in full.items() if k in old_keys}
        for name, ver in OLD.items():
            with self.subTest(prompt=f"{name}.{ver}"):
                p = load_prompt(PROMPTS, name, ver)
                self.assertEqual(p.render(full), p.render(minimal))


class ExamplesMatchSchemas(unittest.TestCase):
    def test_examples(self):
        for target in TARGETS + ["en"]:
            t = load_language(target)
            fp = [c for c in ["en", "tr", "de", "es", "fr"] if c != target]
            v = prompt_vars.target_vars(t, fp)
            with self.subTest(target=target):
                validate(json.loads(v["example_output"]), schema_for("senses_propose", "v6"))
                validate(json.loads(v["vote_example"]), schema_for("senses_vote", "v6"))
                self.assertIn("a person who sells", v["derived_word_example"])
                validate(json.loads(v["content_example"]), schema_for("content_generate", "v4"))
                g = json.loads(v["content_example"])["gender"]
                self.assertEqual(bool(g), t.has_gender)


class PosAndGender(unittest.TestCase):
    def test_unknown_pos(self):
        unknown = [{"pos": "unknown", "source_cefr": "A1"}]
        self.assertIn("chosen by you", prompt_vars.pos_rule(unknown))
        self.assertIn("noun", prompt_vars.allowed_pos(["unknown"]))
        self.assertEqual(prompt_vars.allowed_pos(["noun", "verb"]), ["noun", "verb"])
        self.assertIn("copied", prompt_vars.pos_rule([{"pos": "noun", "source_cefr": "A1"}]))

    def test_gender_problems(self):
        from vocbee.stages.content import gender_problems, grammar_json

        class Ctx:  # minimal stand-in for StageContext
            def __init__(self, code):
                self.target = load_language(code)

        de, es, tr = Ctx("de"), Ctx("es"), Ctx("tr")
        self.assertEqual(gender_problems(de, {"gender": "n"}, "noun"), [])
        self.assertTrue(gender_problems(de, {"gender": ""}, "noun"))
        self.assertTrue(gender_problems(es, {"gender": "n"}, "noun"))       # Spanish has no neuter nouns
        self.assertEqual(gender_problems(es, {"gender": ""}, "verb"), [])
        self.assertEqual(gender_problems(tr, {"gender": ""}, "noun"), [])
        self.assertEqual(gender_problems(de, {"definition": "x"}, "noun"), [])  # old prompt: no field, no check
        self.assertEqual(grammar_json(de, {"gender": "f"}, "noun"), '{"gender": "f"}')
        self.assertIsNone(grammar_json(de, {"gender": "f"}, "verb"))
        self.assertIsNone(grammar_json(tr, {"gender": ""}, "noun"))


if __name__ == "__main__":
    unittest.main()
