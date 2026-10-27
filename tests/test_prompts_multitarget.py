"""Decision 62 (task 2 / G4): language-parameterised prompt versions.

* every new prompt renders for every target × native pair, with no missing or left-over placeholder;
* the OLD prompt versions (English target) render byte-identical whether or not the new variables are passed,
  so the LLM cache key of pipeline_v2.db does not change;
* the example outputs in the prompts match their schemas;
* gender rules and the "unknown" part of speech."""

import json
import unittest

from wabeely import prompt_vars
from wabeely.config import PROJECT_ROOT, load_config
from wabeely.lang import load_language
from wabeely.llm.prompts import load_prompt
from wabeely.llm.schema import validate
from wabeely.llm.schemas import schema_for
from wabeely.stages.common import lang_name

PROMPTS = PROJECT_ROOT / "prompts"
NEW = {"senses_propose": "v6", "senses_vote": "v6", "content_generate": "v4", "content_audit": "v4",
       "content_arbiter": "v4", "translate": "v4", "translate_check": "v5", "translate_arbiter": "v4"}
OLD = {"senses_propose": "v5", "senses_vote": "v4", "content_generate": "v3", "content_audit": "v3",
       "content_arbiter": "v3", "translate": "v3", "translate_check": "v4", "translate_arbiter": "v3"}
TARGETS = ["tr", "de", "es", "fr"]
# decision 68: German gets worked examples (static system message > 1,024 tokens for the OpenAI prompt cache)
WORKED = ("de", "es", "fr")   # decisions 78, 80: Spanish and French use the same versions with their own worked examples
DE_NEW = {**NEW, "senses_propose": "v7", "senses_vote": "v7", "content_generate": "v5", "content_audit": "v5",
          "translate": "v5"}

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
            want = DE_NEW if target in WORKED else NEW
            self.assertEqual({k: load_config(target=target).raw["prompts"][k] for k in NEW}, want)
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
        from wabeely.stages.content import gender_problems, grammar_json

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


class WorkedExamples(unittest.TestCase):
    """Decisions 68 and 78: the German and Spanish prompts carry worked examples; the system message is static
    (identical for every word, so the OpenAI prompt cache can read it) and longer than the 1,024-token cache minimum."""

    def test_static_long_and_complete(self):
        for target in WORKED:
            for native in load_config(target=target).native_langs:
                v1 = variables(target, native)
                v2 = {**v1, "lemma": "Tisch", "pos_list": "noun (B1)", "gloss": "a table", "example": "Der Tisch ist neu.",
                      "other_senses": ["x"], "candidates": ["y"], "definition": "z", "sense_key": "table_furniture"}
                for name, ver in DE_NEW.items():
                    if ver == NEW[name]:
                        continue
                    with self.subTest(target=target, native=native, prompt=f"{name}.{ver}"):
                        p = load_prompt(PROMPTS, name, ver)
                        a, b = p.render(v1), p.render(v2)
                        self.assertEqual(a[0]["content"], b[0]["content"])          # static system message
                        self.assertNotEqual(a[1]["content"], b[1]["content"])
                        self.assertNotIn("{{", a[0]["content"] + a[1]["content"])
                        self.assertGreater(len(a[0]["content"]) / 3.6, 1100)         # ~tokens, with margin
                        self.assertIn(f"Worked examples for {lang_name(target)}", a[0]["content"])

    def test_outputs_match_schemas_and_checks(self):
        from wabeely import checks
        from wabeely.stages.content import example_length_for
        for target in WORKED:
            prof = load_language(target)
            we = prof.prompt["worked_examples"]
            fp = load_config(target=target).raw["senses"]["fingerprint_langs"]
            for line in prompt_vars.worked_propose(we["senses_propose"], fp).splitlines()[1::2]:
                validate(json.loads(line.split("Output: ", 1)[1]), schema_for("senses_propose", "v7"))
            for line in prompt_vars.worked_vote(we["senses_vote"]).splitlines()[1::2]:
                validate(json.loads(line.split("Output: ", 1)[1]), schema_for("senses_vote", "v7"))
            for line in prompt_vars.worked_audit(we["content_audit"]).splitlines()[1::2]:
                validate(json.loads(line.split("Output: ", 1)[1]), schema_for("content_audit", "v5"))
            for native in [c for c in ("en", "tr", "de", "es", "fr") if c != target]:
                nat = load_language(native)
                lines = prompt_vars.worked_translate(we["translate"], native).splitlines()[1::2]
                self.assertTrue(lines, (target, native))
                for line in lines:
                    out = json.loads(line.split("Output: ", 1)[1])
                    validate(out, schema_for("translate", "v5"))
                    self.assertEqual(checks.check_translation(out["translation"], max_words=4, lang=nat), [], out)
            lo, hi = example_length_for(prof)
            for it in we["content_generate"]:
                with self.subTest(target=target, word=it["word"]):
                    validate({k: it[k] for k in ("definition", "example", "form_used", "gender")},
                             schema_for("content_generate", "v5"))
                    self.assertEqual(checks.check_definition(it["definition"], lang=target, lemma=it["word"]), [])
                    self.assertEqual(checks.check_definition_form(it["definition"], pos=it["pos"], profile=prof), [])
                    self.assertEqual(checks.check_example(it["example"], lang=target, lemma=it["word"], min_words=lo,
                                                          max_words=hi), [])

    def test_example_words_not_in_pilot(self):
        for target in WORKED:
            prof = load_language(target)
            words = {it["word"] for items in prof.prompt["worked_examples"].values() for it in items}
            pilot = {ln.split("#")[0].strip() for ln in
                     (PROJECT_ROOT / f"data/pilot/pilot_words_{target}.txt").read_text(encoding="utf-8").splitlines()}
            self.assertEqual(words & pilot, set(), target)

