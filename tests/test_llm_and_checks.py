import threading
import unittest
from datetime import datetime, timezone

from wabeely import checks, db
from wabeely.config import load_config
from wabeely.lang import load_language
from wabeely.llm import BudgetExceeded, FakeProvider, LLMError, LLMGateway, provider_spec
from wabeely.llm.providers import Pricing, ProviderError, Usage
from wabeely.llm.schema import SchemaError, validate
from wabeely.llm.schemas import SCHEMAS
from wabeely.morph import en
from wabeely.stages.senses import decide, merge_sense_lists

TR = load_language("tr")


class Morphology(unittest.TestCase):
    def test_regular_and_irregular(self):
        self.assertTrue({"eats", "eating", "ate", "eaten"} <= en.forms("eat", "verb"))
        self.assertTrue({"stopped", "stopping"} <= en.forms("stop", "verb"))
        self.assertTrue({"studies", "studied", "studying"} <= en.forms("study", "verb"))
        self.assertTrue({"plates"} <= en.forms("plate", "noun"))
        self.assertTrue({"children"} <= en.forms("child", "noun"))
        self.assertTrue({"later", "latest"} <= en.forms("late", "adjective"))
        self.assertTrue({"went", "gone"} <= en.forms("go", "verb"))


class DeterministicChecks(unittest.TestCase):
    def test_definition(self):
        self.assertEqual(checks.check_definition("a flat dish for food", lang="en", lemma="plate"), [])
        self.assertTrue(checks.check_definition("a plate you eat from", lang="en", lemma="plate"))
        self.assertTrue(checks.check_definition("things for eating from, like plates", lang="en", lemma="plate"))
        long = " ".join(["word"] * 16)
        self.assertTrue(checks.check_definition(long, lang="en", lemma="plate"))

    def test_example(self):
        self.assertEqual(checks.check_example("She washed the plates after dinner.", lang="en", lemma="plate"), [])
        self.assertEqual(checks.check_example("We ate pizza at home yesterday.", lang="en", lemma="eat"), [])
        self.assertTrue(checks.check_example("She washed the dishes.", lang="en", lemma="plate"))  # missing + short
        self.assertTrue(checks.check_example("Plate.", lang="en", lemma="plate"))

    def test_turkish_compare(self):
        self.assertEqual(checks.normalize_for_compare("IŞIK", TR), checks.normalize_for_compare("ışık", TR))
        self.assertEqual(checks.normalize_for_compare("İnce ", TR), "ince")
        self.assertNotEqual(checks.normalize_for_compare("ışık", TR), checks.normalize_for_compare("isik", TR))

    def test_translation(self):
        self.assertTrue(checks.check_translation("  "))
        self.assertTrue(checks.check_translation("uyușmak", lang=TR))      # Romanian ș
        self.assertEqual(checks.check_translation("mahkûm", lang=TR), [])
        self.assertEqual(checks.check_translation("Işık", lang=TR), [])
        self.assertEqual(checks.check_translation("evcil hayvan"), [])

    def test_duplicate(self):
        self.assertTrue(checks.check_not_duplicate("A flat dish.", ["a flat dish"], "definition"))


class HintSafety(unittest.TestCase):
    """v2 (2026-10-11): the definition is the first hint, the example the cloze hint."""

    def test_word_family_in_definition(self):
        self.assertTrue(checks.same_family("call", "caller"))
        self.assertTrue(checks.same_family("teach", "teacher"))
        self.assertFalse(checks.same_family("team", "tea"))           # too short to judge
        self.assertFalse(checks.same_family("something", "some"))
        self.assertTrue(checks.check_definition("a person who is making a phone call", lang="en", lemma="caller"))
        self.assertEqual(checks.check_definition("a person who phones someone", lang="en", lemma="caller"), [])
        self.assertEqual(checks.check_definition("a hot drink made from dried leaves", lang="en", lemma="tea"), [])

    def test_cloze(self):
        from wabeely import hints
        self.assertEqual(hints.cloze("The cat leaped onto the kitchen table.", "en", "leap", "leaped"),
                         "The cat ____ onto the kitchen table.")
        self.assertEqual(hints.cloze("The body is made of billions of cells.", "en", "cell"),
                         "The body is made of billions of ____.")
        self.assertEqual(hints.cloze("Bank fees at the bank are high.", "en", "bank"), "____ fees at the ____ are high.")
        self.assertIsNone(hints.cloze("She sat quietly.", "en", "tear"))

    def test_gives_away(self):
        from wabeely import hints
        for tr, ans in [("raket", "racket"), ("banka", "bank"), ("panel", "panel"), ("otel", "hotel")]:
            self.assertTrue(hints.translation_gives_away(tr, ans), tr)
        for tr, ans in [("çay", "tea"), ("hücre", "cell"), ("kurul", "panel"), ("gözyaşı", "tear"), ("ceza", "penalty")]:
            self.assertFalse(hints.translation_gives_away(tr, ans), tr)

    def test_hint_ladder(self):
        from wabeely import hints
        order = [h[0] for h in sorted(hints.HINT_TYPES, key=lambda h: h[2])]
        # decision 90: the app's ladder is definition → cloze → native definition → native example → reveal
        self.assertEqual(order, ["definition", "cloze", "native_definition", "native_example", "translation"])


class FingerprintMerge(unittest.TestCase):
    """v4 (2026-10-11): duplicate senses are merged by the code via tr/de/es fingerprints."""
    L = ["tr", "de", "es"]

    @staticmethod
    def g(key, words):
        return {"sense_key": key, "pos": "noun", "gloss": key, "a_keys": [key], "b_keys": [], "origin": "a_only",
                "fingerprint": [{"lang": l, "word": w} for l, w in zip(["tr", "de", "es"], words)]}

    def run_merge(self, groups):
        from wabeely.stages.senses import merge_by_fingerprint, sense_fingerprint
        fps = [sense_fingerprint(g, self.L) for g in groups]
        kept, absorbed = merge_by_fingerprint(groups, fps, self.L, 2)
        return [k["sense_key"] for k in kept], [(a["sense_key"], a["merged_into"]) for a in absorbed]

    def test_rules(self):
        g = self.g
        self.assertEqual(self.run_merge([g("sewing", ["iğne", "Nadel", "aguja"]), g("injection", ["İğne", "die Nadel", "la aguja"]),
                                         g("dial", ["ibre", "Zeiger", "aguja"])]),
                         (["sewing", "dial"], [("injection", "sewing")]))
        self.assertEqual(self.run_merge([g("bird", ["tavuk", "Huhn", "gallina"]), g("meat", ["tavuk", "Hähnchen", "pollo"])]),
                         (["bird", "meat"], []))           # only Turkish agrees -> stays two senses
        self.assertEqual(self.run_merge([g("money", ["banka", "Bank", "banco"]), g("river", ["kıyı", "Ufer", "orilla"])]),
                         (["money", "river"], []))
        # transitive: a~b and b~c -> all into a
        kept, absorbed = self.run_merge([g("a", ["x", "y", "z"]), g("b", ["x", "y", "q"]), g("c", ["p", "y", "q"])])
        self.assertEqual(kept, ["a"])

    def test_four_languages_avoid_coincidence(self):
        from wabeely.stages.senses import merge_by_fingerprint, sense_fingerprint
        L4 = ["tr", "de", "es", "fr"]

        def g(key, words):
            return {"sense_key": key, "pos": "noun", "gloss": key, "a_keys": [key], "b_keys": [],
                    "fingerprint": [{"lang": l, "word": w} for l, w in zip(L4, words)]}
        groups = [g("music_group", ["grup", "Band", "banda", "groupe"]), g("strip", ["şerit", "Band", "banda", "bande"])]
        kept, absorbed = merge_by_fingerprint(groups, [sense_fingerprint(x, L4) for x in groups], L4, 3)
        self.assertEqual(absorbed, [])     # German/Spanish homonyms alone do not merge (2 of 4)
        groups = [g("sewing", ["iğne", "Nadel", "aguja", "aiguille"]), g("injection", ["iğne", "Nadel", "aguja", "aiguille"])]
        kept, absorbed = merge_by_fingerprint(groups, [sense_fingerprint(x, L4) for x in groups], L4, 3)
        self.assertEqual([a["sense_key"] for a in absorbed], ["injection"])

    def test_native_language_must_agree(self):
        """Pilot 5: free 'available' (müsait) was merged into 'unrestricted' (özgür) because
        de/es/fr say frei/libre/libre for both. The native language must always be shared."""
        from wabeely.stages.senses import merge_by_fingerprint, sense_fingerprint
        L4 = ["tr", "de", "es", "fr"]

        def g(key, words):
            return {"sense_key": key, "pos": "adjective", "gloss": key, "a_keys": [key], "b_keys": [],
                    "fingerprint": [{"lang": l, "word": w} for l, w in zip(L4, words)]}
        groups = [g("unrestricted", ["özgür", "frei", "libre", "libre"]), g("available", ["müsait", "frei", "libre", "libre"])]
        fps = [sense_fingerprint(x, L4) for x in groups]
        self.assertEqual(len(merge_by_fingerprint(groups, fps, L4, 3)[1]), 1)              # old rule: merged
        self.assertEqual(merge_by_fingerprint(groups, fps, L4, 3, ["tr"])[1], [])          # new rule: two senses
        groups = [g("new_plan", ["girişim", "Initiative", "iniciativa", "initiative"]),
                  g("willingness", ["inisiyatif", "Initiative", "iniciativa", "initiative"])]
        self.assertEqual(merge_by_fingerprint(groups, [sense_fingerprint(x, L4) for x in groups], L4, 3, ["tr"])[1], [])
        groups = [g("sewing", ["iğne", "Nadel", "aguja", "aiguille"]), g("injection", ["iğne", "Nadel", "aguja", "aiguille"])]
        kept, absorbed = merge_by_fingerprint(groups, [sense_fingerprint(x, L4) for x in groups], L4, 3, ["tr"])
        self.assertEqual([a["sense_key"] for a in absorbed], ["injection"])                 # still merged
        # a required language that is not probed is ignored
        self.assertEqual(len(merge_by_fingerprint(groups, [sense_fingerprint(x, L4) for x in groups], L4, 3, ["it"])[1]), 1)

    def test_cap_order(self):
        """Pilot 5: right 'exactly' (A2) lost to 'suitable' (B1) at equal commonness."""
        from wabeely.stages.senses import cap_order
        rs = [{"sense_key": "suitable", "commonness": 4.0, "cefr": "B1"},
              {"sense_key": "exactly", "commonness": 4.0, "cefr": "A2"},
              {"sense_key": "correct", "commonness": 1.0, "cefr": "A1"}]
        self.assertEqual([r["sense_key"] for r in sorted(rs, key=cap_order)], ["correct", "exactly", "suitable"])

    def test_norm(self):
        from wabeely.stages.senses import fp_norm
        self.assertEqual(fp_norm("die Nadel", "de"), "nadel")
        self.assertEqual(fp_norm("IŞIK", "tr"), "ışık")
        self.assertEqual(fp_norm("el banco", "es"), "banco")
        self.assertEqual(fp_norm("l'aiguille", "fr"), "aiguille")
        self.assertEqual(fp_norm("pedir prestado", "es"), "pedir prestado")


class ExampleLeak(unittest.TestCase):
    def test_leaking_words(self):
        self.assertEqual(checks.leaking_words("Please mail me the photos as email attachments.", "en", "mail"), ["email"])
        self.assertEqual(checks.leaking_words("My teacher teaches math.", "en", "teacher"), ["teaches"])
        self.assertEqual(checks.leaking_words("Prices are going up at a fast rate.", "en", "rate"), [])
        self.assertEqual(checks.leaking_words("Keep the two groups separate at this rate.", "en", "rate"), [])
        self.assertTrue(checks.check_example("Please mail me the photos as email attachments.", lang="en", lemma="mail"))
        self.assertEqual(checks.check_example("She saved her money at the bank.", lang="en", lemma="bank"), [])

    def test_hint_flags(self):
        from wabeely import hints
        self.assertTrue(hints.translation_gives_away("türbülans", "turbulence"))
        self.assertTrue(hints.translation_gives_away("inisiyatif", "initiative"))
        self.assertFalse(hints.translation_gives_away("plaka", "plate"))
        self.assertTrue(hints.cloze_gives_away("Please ____ me the photos as email attachments.", "en", "mail"))
        self.assertFalse(hints.cloze_gives_away("She saved her money at the ____.", "en", "bank"))


class Consistency(unittest.TestCase):
    """Pilot 4 follow-ups: near-duplicate sibling texts, American spelling, tidy definitions."""

    def test_near_duplicate(self):
        self.assertTrue(checks.check_not_duplicate("I am sorry for breaking your cup.",
                                                   ["I am sorry for breaking your cup yesterday."], "example"))
        self.assertEqual(checks.check_not_duplicate("He used a cloth to plug the leak in the pipe.",
                                                    ["He put a rubber plug in the sink to keep water in."], "example"), [])

    def test_american_spelling(self):
        en = load_language("en")
        self.assertTrue(checks.check_spelling("an organisation or country", lang=en, lemma="bureaucracy"))
        self.assertTrue(checks.check_spelling("Loud music annoys my neighbours.", lang=en, lemma="annoy"))
        self.assertTrue(checks.check_spelling("pale rather than dark in colour", lang=en, lemma="light"))
        self.assertEqual(checks.check_spelling("Realism and criticism; a specialist and an optimist.", lang=en, lemma="x"), [])
        self.assertEqual(checks.check_spelling("She advertised the exercise and was surprised.", lang=en, lemma="x"), [])
        self.assertEqual(checks.check_spelling("The analysis was clear.", lang=en, lemma="x"), [])
        self.assertEqual(checks.check_spelling("a tasty kind of colour", lang=en, lemma="colour"), [])   # the target itself
        self.assertEqual(checks.check_spelling("sağ ve sol", lang=load_language("tr"), lemma="sağ"), [])  # no rules for tr

    def test_example_word_once(self):
        """500-word scale test: the word twice in one example -> two blanks in the cloze."""
        self.assertTrue(checks.check_example("Workers bottle fresh orange juice in sealed bottles.", lang="en", lemma="bottle"))
        self.assertTrue(checks.check_example("We danced all night at the school dance.", lang="en", lemma="dance"))
        self.assertEqual(checks.check_example("She poured water from the bottle into her cup.", lang="en", lemma="bottle"), [])

    def test_prefixed_irregular_verbs(self):
        """500-word scale test: 'undid' was not recognised as a form of 'undo'."""
        self.assertEqual(checks.check_example("I undid the last change and got the file back.", lang="en", lemma="undo"), [])
        self.assertIn("misled", en.verb_forms("mislead"))
        self.assertIn("overcame", en.verb_forms("overcome"))
        self.assertNotIn("reacted", {f for f in en.verb_forms("react") if f.startswith("re") and not f.startswith("react")})

    def test_verb_definition_form(self):
        en = load_language("en")
        self.assertTrue(checks.check_definition_form("direct the work of a group", pos="verb", profile=en))
        self.assertEqual(checks.check_definition_form("to direct the work of a group", pos="verb", profile=en), [])
        self.assertEqual(checks.check_definition_form("To take part", pos="verb", profile=en), [])
        self.assertEqual(checks.check_definition_form("a flat dish", pos="noun", profile=en), [])
        self.assertEqual(checks.check_definition_form("yönetmek", pos="verb", profile=load_language("tr")), [])

    def test_tidy_definition(self):
        self.assertEqual(checks.tidy_definition("Much better than others; extremely good."), "much better than others; extremely good")
        self.assertEqual(checks.tidy_definition("English used in the US.", {"much"}), "English used in the US")
        self.assertEqual(checks.tidy_definition("a flat dish"), "a flat dish")

    def test_tidy_definition_keeps_german_noun(self):
        # decision 74: 'Waren' (goods) is also a form of 'sein'; 'Fehler' a form of 'fehl'
        known, nouns = {"waren", "fehler", "ein", "etwas"}, {"waren", "fehler", "ware"}
        self.assertEqual(checks.tidy_definition("Waren, die man kauft.", known, nouns), "Waren, die man kauft")
        self.assertEqual(checks.tidy_definition("Fehler suchen und verbessern", known, nouns),
                         "Fehler suchen und verbessern")
        self.assertEqual(checks.tidy_definition("Ein Gerät zum Kochen", known, nouns), "ein Gerät zum Kochen")
        self.assertEqual(checks.tidy_definition("Etwas sauber machen", known, nouns), "etwas sauber machen")


class IdRegistryTest(unittest.TestCase):
    def test_stable_and_never_reused(self):
        import tempfile
        from pathlib import Path

        from wabeely.ids import IdRegistry
        path = Path(tempfile.mkdtemp()) / "ids.tsv"
        r = IdRegistry(path)
        a = r.get("sense", "en:bank:money_institution")
        b = r.get("sense", "en:bank:river_side")
        w = r.get("word", "en:bank")
        self.assertEqual((a, b, w), (1, 2, 1))
        r.save()
        r2 = IdRegistry(path)
        self.assertEqual(r2.get("sense", "en:bank:river_side"), 2)
        self.assertEqual(r2.get("sense", "en:light:not_heavy"), 3)
        self.assertEqual(r2.new, 1)


class Senses2bAnd2c(unittest.TestCase):
    def test_merge_pos(self):
        a = [{"sense_key": "direction_side", "pos": "adverb", "gloss": "toward the side opposite to left"}]
        b = [{"sense_key": "direction_side", "pos": "adjective", "gloss": "on the side opposite to left"}]
        m = merge_sense_lists(a, b, ["adjective", "adverb", "noun"])
        self.assertEqual([(g["sense_key"], g["pos"]) for g in m.groups], [("direction_side", "adjective")])
        a2 = [{"sense_key": "illumination", "pos": "noun", "gloss": "brightness"}]
        self.assertEqual(merge_sense_lists(a2, a2, ["adjective", "noun"]).groups[0]["pos"], "noun")


    def test_merge_exact_and_similar(self):
        a = [{"sense_key": "money_institution", "gloss": "an organisation that keeps and lends money"},
             {"sense_key": "river_side", "gloss": "the land along the side of a river"}]
        b = [{"sense_key": "money_institution", "gloss": "a company that holds money"},
             {"sense_key": "river_side", "gloss": "ground next to a river"}]
        m = merge_sense_lists(a, b)
        self.assertTrue(m.fully_matched)
        self.assertFalse(m.ambiguous)
        self.assertEqual([g["sense_key"] for g in m.groups], ["money_institution", "river_side"])

    def test_merge_unmatched_kept_separately(self):
        a = [{"sense_key": "dish", "gloss": "flat dish for food"}]
        b = [{"sense_key": "dish", "gloss": "flat dish for food"},
             {"sense_key": "vehicle_number", "gloss": "metal sign with a car's number"}]
        m = merge_sense_lists(a, b)
        self.assertFalse(m.fully_matched)
        self.assertEqual([g["origin"] for g in m.groups], ["both", "b_only"])

    def test_merge_ambiguous(self):
        a = [{"sense_key": "river_side", "gloss": "the land along the side of a river"}]
        b = [{"sense_key": "river_bank", "gloss": "land beside a river"}]
        self.assertTrue(merge_sense_lists(a, b).ambiguous)

    def vote(self, keep=True, cefr="A1", ge=True):
        return {"sense_key": "x", "keep": keep, "cefr": cefr, "game_eligible": ge, "commonness_rank": 1, "reason": ""}

    def test_decide_rules(self):
        scope = ["A1", "A2", "B1", "B2", "C1"]
        d = decide(self.vote(), self.vote(), scope)
        self.assertEqual((d.keep, d.cefr, d.cefr_disputed, d.needs_arbiter), (True, "A1", False, False))
        d = decide(self.vote(cefr="B1"), self.vote(cefr="A2"), scope)
        self.assertEqual((d.cefr, d.cefr_disputed), ("A2", True))
        self.assertTrue(decide(self.vote(cefr="A1"), self.vote(cefr="B1"), scope).needs_arbiter)
        self.assertTrue(decide(self.vote(), self.vote(keep=False), scope).needs_arbiter)
        d = decide(self.vote(keep=False), self.vote(keep=False), scope)
        self.assertEqual((d.keep, d.needs_arbiter), (False, False))
        self.assertFalse(decide(self.vote(ge=True), self.vote(ge=False), scope).game_eligible)
        self.assertTrue(decide(None, self.vote(), scope).needs_arbiter)


class PrimaryTranslation(unittest.TestCase):
    def test_pick_primary(self):
        from wabeely.stages.content import clean_alternatives, pick_primary
        own = {"acceptable": True, "better": "own"}
        prop = {"acceptable": True, "better": "proposed"}
        eq = {"acceptable": True, "better": "equal"}
        self.assertEqual(pick_primary("kanape", "kanepe", eq, own), "kanepe")
        self.assertEqual(pick_primary("kıyı", "nehir kıyısı", own, prop), "kıyı")
        self.assertIsNone(pick_primary("a", "b", own, own))          # -> arbiter
        self.assertEqual(pick_primary("tavuk eti", "tavuk", eq, eq), "tavuk")
        self.assertEqual(pick_primary("x y", "z", {"acceptable": True}, {"acceptable": True}), "z")  # v1 checks
        self.assertEqual(clean_alternatives(["Banka", "market alışverişinde alınan ürünler", "erzak", "erzak"],
                                            "banka", TR), ["erzak"])
        self.assertEqual(clean_alternatives(["a", "b", "c", "d"], "x", TR), ["a", "b", "c"])     # at most 3
        # pilot 6: spelling variants are not alternatives
        self.assertEqual(clean_alternatives(["silüet"], "siluet", TR), [])
        self.assertEqual(clean_alternatives(["mahkûm etmek", "suçlu bulmak"], "mahkum etmek", TR), ["suçlu bulmak"])
        self.assertEqual(clean_alternatives(["yazdırmak", "kayıt"], "yazdirmak", TR), ["kayıt"])   # one letter apart
        self.assertEqual(clean_alternatives(["kıyı"], "kayı", TR), ["kıyı"])           # short words: never variants
        self.assertEqual(clean_alternatives(["dilim"], "kademe", TR), ["dilim"])

    def test_shared_equivalents(self):
        """Pilot 6: an alternative is kept only if both translators proposed it."""
        from wabeely.stages.content import shared_equivalents
        ra = {"translation": "sinirlendirmek", "alternatives": ["kızdırmak", "rahatsız etmek"]}
        rb = {"translation": "Kızdırmak", "alternatives": ["sinirlendirmek", "canını sıkmak"]}
        self.assertEqual(shared_equivalents(ra, rb, TR), ["sinirlendirmek", "kızdırmak"])
        self.assertEqual(shared_equivalents({"translation": "a", "alternatives": []}, {"translation": "b"}, TR), [])

    def test_repair_translate_check(self):
        """500-word scale test: DeepSeek put the translation itself into 'better' six times in a row."""
        from wabeely.llm.schemas import repair
        v = {"own": "müfettiş", "proposed": "denetçi"}
        self.assertEqual(repair("translate_check", {"acceptable": True, "better": "müfettiş", "reason": "r"}, v)["better"], "own")
        self.assertEqual(repair("translate_check", {"acceptable": True, "better": "Denetçi", "reason": "r"}, v)["better"], "proposed")
        self.assertEqual(repair("translate_check", {"acceptable": True, "better": "sahip", "reason": "r"}, v)["better"], "equal")
        ok = {"acceptable": True, "better": "own", "reason": "r"}
        self.assertEqual(repair("translate_check", ok, v), ok)
        self.assertEqual(repair("translate", {"translation": "x"}, v), {"translation": "x"})
        vote = {"votes": [{"sense_key": "k", "keep": True, "cefr": "A1", "game_eligible": True,
                           "commonness_rank": 1, "reason": "r", "pos": "noun"}]}
        self.assertNotIn("pos", repair("senses_vote", vote, {})["votes"][0])
        # TR full run: 'cef' for 'cefr' in every retry ('rağmen') → renamed; unrelated keys still dropped
        typo = {"votes": [{"sense_key": "despite", "keep": True, "cef": "A2", "game_eligible": True,
                           "commonness_rank": 1, "reason": "r", "pos": "postposition"}]}
        fixed = repair("senses_vote", typo, {})["votes"][0]
        self.assertEqual(fixed["cefr"], "A2")
        self.assertNotIn("cef", fixed)
        self.assertNotIn("pos", fixed)

    def test_arbiter_alternatives_confirmed(self):
        """Pilot 7: an arbiter-only alternative (the misspelling 'afedersin') is dropped."""
        from wabeely.stages.content import confirmed_by_translators
        ra = {"translation": "üzgün", "alternatives": ["pişman"]}
        rb = {"translation": "özür dilerim", "alternatives": ["Üzgünüm"]}
        self.assertEqual(confirmed_by_translators(["kusura bakma", "afedersin", "üzgünüm", "pişman"], ra, rb, TR),
                         ["üzgünüm", "pişman"])

    def test_distinct_primaries(self):
        """Pilot 6 export: a less common sibling switches to a validated alternative when its
        primary is already taken (head 'leader': baş → yönetici); no alternative -> unchanged."""
        from wabeely.export import distinct_primaries
        norm = lambda t: checks.normalize_for_compare(t, TR)  # noqa: E731
        never = lambda t: False  # noqa: E731
        entries = [(1, ["baş"]), (2, ["baş", "yönetici", "başkan"]), (3, ["yönetmek"])]
        out, changed = distinct_primaries(entries, norm, never)
        self.assertEqual(out[2], ["yönetici", "baş", "başkan"])
        self.assertEqual(changed, [2])
        out, changed = distinct_primaries([(1, ["hedef"]), (2, ["hedef"])], norm, never)
        self.assertEqual((out[2], changed), (["hedef"], []))
        # an alternative that gives the answer away is not promoted
        out, changed = distinct_primaries([(1, ["yüz"]), (2, ["Yüz", "banner"])], norm, lambda t: t == "banner")
        self.assertEqual(changed, [])


class SchemaValidation(unittest.TestCase):
    def test_validate(self):
        validate({"acceptable": True, "reason": "ok"}, SCHEMAS["translate_check"])
        with self.assertRaises(SchemaError):
            validate({"acceptable": "yes", "reason": "ok"}, SCHEMAS["translate_check"])
        with self.assertRaises(SchemaError):
            validate({"acceptable": True}, SCHEMAS["translate_check"])
        with self.assertRaises(SchemaError):
            validate({"unsuitable": False, "unsuitable_reason": "",
                      "senses": [{"sense_key": "a", "gloss": "b"}] * 4}, SCHEMAS["senses_propose"])
        validate({"unsuitable": False, "unsuitable_reason": "",
                  "senses": [{"sense_key": "a", "pos": "noun", "gloss": "b"}] * 4}, SCHEMAS["senses_propose.v3"])
        validate({"unsuitable": False, "unsuitable_reason": "",
                  "senses": [{"sense_key": "a", "pos": "noun", "gloss": "b",
                              "fingerprint": [{"lang": "tr", "word": "x"}]}]}, SCHEMAS["senses_propose.v4"])
        with self.assertRaises(SchemaError):   # v4 needs a fingerprint
            validate({"unsuitable": False, "unsuitable_reason": "",
                      "senses": [{"sense_key": "a", "pos": "noun", "gloss": "b"}]}, SCHEMAS["senses_propose.v4"])
        with self.assertRaises(SchemaError):   # v3 needs a POS per sense
            validate({"unsuitable": False, "unsuitable_reason": "",
                      "senses": [{"sense_key": "a", "gloss": "b"}]}, SCHEMAS["senses_propose.v3"])


class PricingRules(unittest.TestCase):
    def test_offpeak(self):
        p = Pricing(input=0.30, cached_input=0.006, output=1.20, offpeak_discount=0.5,
                    peak_utc=["01:00-04:00", "06:00-10:00"])
        u = Usage(input_tokens=1_000_000, cached_tokens=0, output_tokens=1_000_000)
        peak = datetime(2026, 9, 28, 7, 0, tzinfo=timezone.utc)      # Monday 07:00
        off = datetime(2026, 9, 28, 12, 0, tzinfo=timezone.utc)      # Monday 12:00
        weekend = datetime(2026, 9, 27, 7, 0, tzinfo=timezone.utc)   # Sunday
        self.assertAlmostEqual(p.cost(u, peak), 1.50)
        self.assertAlmostEqual(p.cost(u, off), 0.75)
        self.assertAlmostEqual(p.cost(u, weekend), 0.75)

    def test_cached_tokens(self):
        p = Pricing(input=1.0, cached_input=0.1, output=0.0)
        self.assertAlmostEqual(p.cost(Usage(input_tokens=1_000_000, cached_tokens=500_000)), 0.55)

    def test_openai_prompt_cache(self):
        from wabeely.llm.providers import Pricing, Usage, parse_usage, with_prompt_cache
        body = {"model": "m", "messages": [{"role": "system", "content": "rules"}, {"role": "user", "content": "x"}]}
        out = with_prompt_cache(body, "explicit")
        self.assertEqual(out["prompt_cache_options"], {"mode": "explicit"})
        self.assertEqual(out["messages"][0]["content"][0]["prompt_cache_breakpoint"], {"mode": "explicit"})
        self.assertEqual(out["messages"][1]["content"], "x")
        self.assertEqual(body["messages"][0]["content"], "rules")          # original body (cache key) untouched
        self.assertIs(with_prompt_cache(body, None), body)
        u = parse_usage({"usage": {"prompt_tokens": 2000, "completion_tokens": 10,
                                   "prompt_tokens_details": {"cached_tokens": 0, "cache_write_tokens": 1024}}})
        self.assertEqual(u.cache_write_tokens, 1024)
        p = Pricing(input=0.10, cached_input=0.01, output=0.50, cache_write=1.25)
        # 976 fresh × 0.10 + 1024 written × 0.125 + 10 out × 0.50
        self.assertAlmostEqual(p.cost(u), (976 * 0.10 + 1024 * 0.125 + 10 * 0.50) / 1e6)


class ScriptedProvider:
    def __init__(self, spec, script):
        self.spec = spec
        self.script = list(script)
        self.sent = 0

    def has_key(self):
        return True

    def send(self, body, meta):
        self.sent += 1
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item, Usage(input_tokens=1000, output_tokens=100)


class Gateway(unittest.TestCase):
    def setUp(self):
        self.cfg = load_config()
        self.conn = db.connect(":memory:")

    def gw(self, script, **run):
        spec = provider_spec(self.cfg, "openai")
        prov = ScriptedProvider(spec, script)
        self.cfg.raw.setdefault("run", {}).update(run)
        g = LLMGateway(self.cfg, self.conn, threading.Lock(), providers={"openai": prov}, sleep=lambda s: None)
        return g, prov

    def v(self):
        return {"target_lang_name": "English", "native_lang_name": "Turkish", "lemma": "bank", "pos": "noun",
                "sense_key": "money", "gloss": "g", "own": "banka", "proposed": "banka",
                "example": "I put my savings in the bank."}

    def test_cache_and_retry(self):
        ok = '{"acceptable": true, "better": "equal", "reason": "fine"}'
        g, prov = self.gw([ProviderError("HTTP 429", True), "not json", '{"acceptable": 1}', ok])
        out = g.call("openai", "translate_check", self.v(), stage="t")
        self.assertEqual(out["acceptable"], True)
        self.assertEqual(prov.sent, 4)
        out2 = g.call("openai", "translate_check", self.v(), stage="t")   # cached
        self.assertEqual(out2, out)
        self.assertEqual(prov.sent, 4)
        row = self.conn.execute("SELECT attempts, status, cost_usd FROM llm_calls").fetchone()
        self.assertEqual((row[0], row[1]), (4, "ok"))
        self.assertGreater(row[2], 0)

    def test_non_retryable(self):
        g, prov = self.gw([ProviderError("HTTP 401", False)])
        with self.assertRaises(LLMError):
            g.call("openai", "translate_check", self.v(), stage="t")
        self.assertEqual(prov.sent, 1)
        self.assertEqual(self.conn.execute("SELECT status FROM llm_calls").fetchone()[0], "error")

    def test_budget(self):
        ok = '{"acceptable": true, "better": "equal", "reason": "fine"}'
        g, _ = self.gw([ok, ok], max_cost_usd=0.0000001)
        g.call("openai", "translate_check", self.v(), stage="t")
        with self.assertRaises(BudgetExceeded):
            g.call("openai", "translate_check", {**self.v(), "lemma": "tea"}, stage="t")

    def test_request_never_contains_key(self):
        import os
        old = os.environ.get("OPENAI_API_KEY")
        os.environ["OPENAI_API_KEY"] = "sk-test-secret-123"
        self.addCleanup(lambda: os.environ.pop("OPENAI_API_KEY") if old is None else os.environ.__setitem__("OPENAI_API_KEY", old))
        ok = '{"acceptable": true, "better": "equal", "reason": "fine"}'
        g, _ = self.gw([ok])
        g.call("openai", "translate_check", self.v(), stage="t")
        dump = "\n".join(str(tuple(r)) for r in self.conn.execute("SELECT * FROM llm_calls"))
        self.assertNotIn("sk-test-secret-123", dump)


if __name__ == "__main__":
    unittest.main()
