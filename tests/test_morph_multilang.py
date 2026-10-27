"""Decision 63 (task 2 / G5–G6): morphology for de/es/fr/tr (Wikidata forms CC0 + rules; Turkish via zeyrek),
language-aware deterministic checks, cloze + highlight span, word-level play_form, per-target report and pilot."""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

import yaml

from wabeely import checks, db, hints, morph
from wabeely.config import PROJECT_ROOT, load_config
from wabeely.ingest import run_ingest
from wabeely.lang import load_language
from wabeely.morph import wikidata

HAVE_WD = {l: bool(wikidata.table(l)) for l in ("de", "es", "fr")}
try:
    import zeyrek  # noqa: F401
    HAVE_ZEYREK = True
except ImportError:  # pragma: no cover
    HAVE_ZEYREK = False


class Rules(unittest.TestCase):
    """Rule-based forms (no Wikidata needed)."""

    def test_german(self):
        for tok, lemma in [("häuser", "Haus"), ("tische", "Tisch"), ("gemacht", "machen"), ("machte", "machen"),
                           ("angerufen", "anrufen"), ("schönen", "schön"), ("schöner", "schön")]:
            self.assertTrue(morph.is_form("de", tok, lemma), (tok, lemma))
        self.assertFalse(morph.is_form("de", "tisch", "Haus"))

    def test_spanish(self):
        for tok, lemma in [("hablaron", "hablar"), ("comiendo", "comer"), ("comiéndolo", "comer"), ("niñas", "niño"),
                           ("canciones", "canción"), ("veces", "vez"), ("jactaba", "jactarse"), ("llamarse", "llamar")]:
            self.assertTrue(morph.is_form("es", tok, lemma), (tok, lemma))
        self.assertFalse(morph.is_form("es", "perro", "gato"))

    def test_french(self):
        for tok, lemma in [("mangeons", "manger"), ("finissons", "finir"), ("chevaux", "cheval"), ("vendu", "vendre"),
                           ("lave", "se laver"), ("heureuse", "heureux")]:
            self.assertTrue(morph.is_form("fr", tok, lemma), (tok, lemma))

    def test_english_unchanged(self):
        self.assertTrue(morph.is_form("en", "undid", "undo"))
        self.assertEqual(morph.forms("en", "bank", "noun"), {"bank", "banks", "bank's", "banks'"})


@unittest.skipUnless(all(HAVE_WD.values()), "data/derived/wikidata/*_forms.tsv yok (tools/reduce_wikidata_lexemes.py)")
class WikidataForms(unittest.TestCase):
    def test_irregular_forms(self):
        self.assertTrue(morph.is_form("de", "ging", "gehen"))
        self.assertTrue(morph.is_form("es", "fui", "ir"))
        self.assertTrue(morph.is_form("fr", "yeux", "œil"))
        self.assertTrue(morph.is_form("de", "rufe", "anrufen"))   # separable verb: "ich rufe dich an"

    def test_german_nouns(self):
        # decision 74: definitions starting "Essen …", "Ausruf, …", "Waren …" keep their capital in the export
        n = wikidata.nouns("de")
        self.assertTrue({"essen", "ausruf", "waren"} <= n)
        self.assertNotIn("schnell", n)


@unittest.skipUnless(HAVE_ZEYREK, "zeyrek kurulu değil (requirements-multilang.txt)")
class Turkish(unittest.TestCase):
    def test_is_form(self):
        for tok, lemma in [("yüzümü", "yüz"), ("gidiyor", "gitmek"), ("kitabı", "kitap"), ("ağzı", "ağız"),
                           ("evlerimizde", "ev"), ("geldim", "gelmek"), ("Ankara'ya", "Ankara")]:
            self.assertTrue(checks.is_form_token(tok.lower(), "tr", lemma), (tok, lemma))
        self.assertFalse(morph.is_form("tr", "banyoda", "banka"))
        # zeyrek reduces derived verbs to their root (adlandırdı → ad, adlanmak); review of 2026-10-17
        for tok in ("adlandırdı", "adlandırmadı"):
            self.assertTrue(checks.is_form_token(tok, "tr", "adlandırmak"), tok)
        self.assertFalse(checks.is_form_token("yüzük", "tr", "yüz"))

    def test_fix_example_length_follows_target(self):
        from wabeely.fixes import check_fix
        from wabeely.lang import load_language
        tr, en = load_language("tr"), load_language("en")
        fix = {"field": "example", "new_value": "Toplantıya gelmemesini saygısızlık addettiler.", "form_used": "addettiler"}
        self.assertEqual(check_fix(fix, {"pos": "verb"}, "addetmek", tr, en, ["A1", "C1"]), [])
        for lemma, ex, fu in [("kaşık", "Çorbayı kaşıkla yavaşça karıştırdım.", "kaşıkla"),
                              ("isabet", "İsabet oldu, ben de tam seni arayacaktım.", "İsabet"),
                              ("ihtiyacı olmak", "Bu akşam senin yardımına ihtiyacım olacak.", "ihtiyacım olacak")]:
            fix = {"field": "example", "new_value": ex, "form_used": fu}
            self.assertEqual(check_fix(fix, {"pos": "noun"}, lemma, tr, en, ["A1"]), [], lemma)
        fix = {"field": "example", "new_value": "Bu elbise düğün için uygun olur mu?", "form_used": "uygun olur"}
        self.assertEqual(check_fix(fix, {"pos": "verb"}, "uygun olmak", tr, en, ["A1"]), [])
        bad = {"field": "example", "new_value": "Çorbayı tabakla yavaşça karıştırdım.", "form_used": "tabakla"}
        self.assertTrue(check_fix(bad, {"pos": "noun"}, "kaşık", tr, en, ["A1"]))

    def test_example_check(self):
        self.assertEqual(checks.check_example("Sabahları yüzümü soğuk suyla yıkarım.", lang="tr", lemma="yüz",
                                              min_words=4, max_words=10), [])
        probs = checks.check_example("Yüzünü yıkadı ve yüzü kızardı.", lang="tr", lemma="yüz", min_words=4, max_words=10)
        self.assertTrue(any("only once" in p for p in probs))

    def test_definition_family(self):
        self.assertTrue(checks.check_definition("öğretmenin yaptığı iş", lang="tr", lemma="öğretmek"))


class Checks(unittest.TestCase):
    def test_french_elision(self):
        self.assertTrue(checks.contains_lemma("Il boit de l'eau froide.", "fr", "eau"))
        self.assertEqual(checks.check_example("Il boit de l'eau froide le matin.", lang="fr", lemma="eau"), [])

    def test_german_compound_family(self):
        probs = checks.check_definition("ein Zimmer in der Schule", lang="de", lemma="Klassenzimmer")
        self.assertTrue(probs and "family" in probs[0])
        self.assertTrue(checks.leaking_words("Ich habe ein Bankkonto eröffnet.", "de", "Bank"))

    def test_verb_definition_shape(self):
        tr, de, es, fr, en = (load_language(c) for c in ("tr", "de", "es", "fr", "en"))
        self.assertEqual(checks.check_definition_form("su ve sabunla kirini gidermek", pos="verb", profile=tr), [])
        self.assertTrue(checks.check_definition_form("kiri su ile giderir", pos="verb", profile=tr))
        self.assertEqual(checks.check_definition_form("etwas mit Wasser sauber machen", pos="verb", profile=de), [])
        self.assertEqual(checks.check_definition_form("quitar la suciedad con agua", pos="verb", profile=es), [])
        self.assertEqual(checks.check_definition_form("enlever la saleté avec de l'eau", pos="verb", profile=fr), [])
        self.assertEqual(checks.check_definition_form("se déplacer vers un lieu", pos="verb", profile=fr), [])
        self.assertTrue(checks.check_definition_form("la saleté part", pos="verb", profile=fr))
        self.assertTrue(checks.check_definition_form("direct the work", pos="verb", profile=en))
        self.assertEqual(checks.check_definition_form("ein Möbelstück", pos="noun", profile=de), [])


class ClozeAndHighlight(unittest.TestCase):
    def test_spans(self):
        cases = [
            ("Sabahları yüzümü soğuk suyla yıkarım.", "tr", "yüz", "yüzümü", "Sabahları ____ soğuk suyla yıkarım.", "yüzümü"),
            ("Il boit de l'eau froide.", "fr", "eau", "eau", "Il boit de l'____ froide.", "eau"),
            ("Ich bringe mein Gehalt zur Bank.", "de", "Bank", "Bank", "Ich bringe mein Gehalt zur ____.", "Bank"),
            ("Cada mes llevo mi sueldo al banco.", "es", "banco", None, "Cada mes llevo mi sueldo al ____.", "banco"),
            ("She earned her master's in science.", "en", "master", None, "She earned her ____'s in science.", "master"),
            # decision 71: hyphenated word and split separable verb, found through form_used
            ("Ich schicke dir heute noch eine E-Mail.", "de", "E-Mail", "E-Mail", "Ich schicke dir heute noch eine ____.",
             "E-Mail"),
            ("Später stellte sich heraus, dass er recht hatte.", "de", "herausstellen", "stellte sich heraus",
             "Später ____, dass er recht hatte.", "stellte sich heraus"),
        ]
        for ex, lang, lemma, fu, cz, hl in cases:
            if lang == "tr" and not HAVE_ZEYREK:
                continue
            with self.subTest(lang=lang):
                self.assertEqual(hints.cloze(ex, lang, lemma, fu), cz)
                a, b = hints.highlight_span(ex, lang, lemma, fu)
                self.assertEqual(ex[a:b], hl)


class WordPlay(unittest.TestCase):
    def test_turkish_verb_vs_noun(self):
        tr = load_language("tr")
        self.assertEqual(tr.word_play("gelmek", ["verb"]), ("GEL", {"verb"}))
        self.assertEqual(tr.word_play("kaymak", ["noun", "verb"]), ("KAYMAK", {"noun"}))   # cream first
        self.assertEqual(tr.word_play("kaymak", ["verb", "noun"]), ("KAY", {"verb"}))
        self.assertEqual(load_language("en").word_play("bank", ["noun", "verb"]), ("BANK", {"noun", "verb"}))


class TargetPlumbing(unittest.TestCase):
    def test_pilot_and_report_per_target(self):
        from wabeely.report import target_suffix
        cfg = load_config(target="de")
        self.assertEqual(cfg.raw["pilot"]["word_list"], "data/pilot/pilot_words_de.txt")
        self.assertEqual(cfg.raw["pilot"]["must_include"], [])
        self.assertEqual(target_suffix(cfg), "_de")
        self.assertEqual(target_suffix(load_config()), "")
        self.assertEqual(load_config().raw["pilot"]["word_list"], "data/pilot/pilot_words_v1.txt")
        words = [l.split("#")[0].strip() for l in (PROJECT_ROOT / "data/pilot/pilot_words_de.txt").read_text(
            encoding="utf-8").splitlines() if l.split("#")[0].strip()]
        self.assertEqual(len(words), 90)
        self.assertNotIn("Bank", words)     # prompt example word (decision 62)

    def test_candidate_hints_reach_words_extra(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(PROJECT_ROOT / "languages", tmp / "languages")
            d = tmp / "data/derived/candidates"
            d.mkdir(parents=True)
            (d / "de.tsv").write_text(
                "lemma\tanchor_cefr\tbridge_cefr\tfreq_cefr\tfreq_rank\tpos\tgender\tplay_len\tsources\tflags\tkeep\ttier\ten_senses\n"
                "Tisch\tA1\tA1\tA1\t300\tnoun\tm\t5\tbridge\t\t1\tcore\t\n"
                "Band\tA2\tA2\tA2\t900\tnoun\tf,m,n\t4\tbridge\tgender_ambiguous\t1\tcore\t\n", encoding="utf-8")
            raw = yaml.safe_load((PROJECT_ROOT / "config.yaml").read_text(encoding="utf-8"))
            (tmp / "config.yaml").write_text(yaml.safe_dump(raw, allow_unicode=True), encoding="utf-8")
            cfg = load_config(tmp / "config.yaml", root=tmp, target="de")
            conn = db.connect(cfg.path("pipeline_db"))
            run_ingest(cfg, conn)
            extra = {r["lemma"]: json.loads(r["extra"]) for r in conn.execute("SELECT lemma, extra FROM words")}
            self.assertEqual(extra["Tisch"], {"gender": "m", "freq_rank": 300})
            self.assertEqual(extra["Band"], {"freq_rank": 900})    # ambiguous gender is not a hint
            from wabeely.stages.content import gender_hint
            row = conn.execute("SELECT * FROM words WHERE lemma='Tisch'").fetchone()
            self.assertEqual(gender_hint(row), "m")
            conn.close()
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
