"""Multi-target pipeline (decision 60, task 2 / D1–D2): --target config, play_form, candidates adapter, ingest."""

import shutil
import tempfile
import unittest
from pathlib import Path

import yaml

from wabeely import db
from wabeely.config import PROJECT_ROOT, load_config
from wabeely.ingest import R_MULTIWORD, R_PROPER_NOUN, build_candidates, normalize_headword, run_ingest
from wabeely.lang import load_language
from wabeely.sources import RawEntry, get_adapter

DE, ES, FR, TR, EN = (load_language(c) for c in ("de", "es", "fr", "tr", "en"))
LEVELS = ["A1", "A2", "B1", "B2", "C1"]


class TargetConfig(unittest.TestCase):
    def test_default_is_legacy_single_target(self):
        cfg = load_config()
        self.assertEqual((cfg.target_lang, cfg.native_langs), ("en", ["tr"]))
        self.assertTrue(str(cfg.path("pipeline_db")).endswith("pipeline_v2.db"))

    def test_en_target_keeps_v2_db_and_gets_four_natives(self):
        cfg = load_config(target="en")
        self.assertTrue(str(cfg.path("pipeline_db")).endswith("pipeline_v2.db"))
        self.assertEqual(cfg.native_langs, ["tr", "de", "es", "fr"])
        self.assertEqual(cfg.raw["senses"]["fingerprint_required"], ["tr"])

    def test_de_target(self):
        cfg = load_config(target="de")
        self.assertEqual(cfg.target_lang, "de")
        self.assertTrue(str(cfg.path("pipeline_db")).endswith("pipeline_de.db"))
        self.assertEqual(cfg.native_langs, ["en", "tr", "es", "fr"])
        self.assertEqual(cfg.raw["senses"]["fingerprint_langs"], ["en", "tr", "es", "fr"])
        self.assertEqual(cfg.raw["senses"]["fingerprint_required"], ["en"])
        self.assertEqual(cfg.sources_for("de")[0]["adapter"], "candidates")

    def test_unknown_target(self):
        with self.assertRaises(ValueError):
            load_config(target="it")


class PlayForm(unittest.TestCase):
    """Decision 58: what the wheel/grid shows."""

    def test_french_drops_accents(self):
        self.assertEqual(FR.play_form("café"), "CAFE")
        self.assertEqual(FR.play_form("œuf"), "OEUF")
        self.assertEqual(FR.play_form("être"), "ETRE")

    def test_spanish_keeps_enye(self):
        self.assertEqual(ES.play_form("mañana"), "MAÑANA")
        self.assertEqual(ES.play_form("canción"), "CANCION")

    def test_german_umlauts_and_eszett(self):
        self.assertEqual(DE.play_form("Tisch"), "TISCH")
        self.assertEqual(DE.play_form("Bär"), "BÄR")
        self.assertEqual(DE.play_form("heißen", {"verb"}), "HEISSEN")
        self.assertIsNone(DE.play_form("Kühlschrank"))          # 11 letters: matching game only

    def test_turkish_verb_stem_and_letters(self):
        self.assertEqual(TR.play_form("gelmek", {"verb"}), "GEL")
        self.assertEqual(TR.play_form("istemek", {"verb"}), "İSTE")
        self.assertEqual(TR.play_form("kaymak", {"noun"}), "KAYMAK")   # nouns keep -mak
        self.assertIsNone(TR.play_form("yemek", {"verb"}))             # stem "ye" is too short
        self.assertEqual(TR.play_form("ılık"), "ILIK")
        self.assertEqual(TR.play_form("kâğıt"), "KAĞIT")

    def test_multiword_never_on_the_wheel(self):
        self.assertIsNone(TR.play_form("yardım etmek", {"verb"}))
        self.assertIsNone(FR.play_form("être d'accord"))

    def test_english_unchanged(self):
        self.assertEqual(EN.play_form("bank"), "BANK")
        self.assertIsNone(EN.play_form("strawberry"))


class LemmaRules(unittest.TestCase):
    def test_german_nouns_are_not_proper_nouns(self):
        self.assertEqual(normalize_headword("Tisch", DE).lemma, "Tisch")
        self.assertEqual(normalize_headword("heißen", DE).lemma, "heißen")
        self.assertEqual(normalize_headword("Tom Sawyer", DE).reason, R_MULTIWORD)
        self.assertEqual(normalize_headword("April", EN).reason, R_PROPER_NOUN)   # English unchanged

    def test_accented_lemmas(self):
        self.assertEqual(normalize_headword("café", FR).lemma, "café")
        self.assertEqual(normalize_headword("mañana", ES).lemma, "mañana")
        self.assertEqual(normalize_headword("kâğıt", TR).lemma, "kâğıt")

    def test_multiword_only_when_the_source_allows_it(self):
        self.assertEqual(normalize_headword("yardım etmek", TR).reason, R_MULTIWORD)
        self.assertEqual(normalize_headword("yardım etmek", TR, allow_multiword=True).lemma, "yardım etmek")
        self.assertEqual(normalize_headword("être d'accord", FR, allow_multiword=True).lemma, "être d'accord")

    def test_hyphen_and_apostrophe_lemmas(self):
        self.assertEqual(normalize_headword("peut-être", FR).lemma, "peut-être")
        self.assertEqual(normalize_headword("aujourd'hui", FR).lemma, "aujourd'hui")
        self.assertEqual(normalize_headword("E-Mail", DE).lemma, "E-Mail")
        self.assertEqual(normalize_headword("Rad fahren", DE, allow_multiword=True).lemma, "Rad fahren")
        self.assertEqual(normalize_headword("GmbH", DE).reason, R_PROPER_NOUN)
        self.assertEqual(normalize_headword("e-posta", TR).lemma, "e-posta")
        self.assertIsNone(FR.play_form("peut-être"))                  # matching game only
        self.assertEqual(DE.play_form("Café"), "CAFE")

    def test_unknown_pos_is_accepted(self):
        cands, rej, _ = build_candidates([(RawEntry("c", "chez", "unknown", "A1"), LEVELS)], FR)
        self.assertEqual(rej, [])
        self.assertIn(("chez", "unknown"), cands)


TSV = """# test candidates
lemma\tanchor_cefr\tbridge_cefr\tfreq_cefr\tfreq_rank\tpos\tgender\tplay_len\tsources\tflags\tkeep\ttier\ten_senses
Tisch\tA1\tA1\tA1\t300\tnoun\tm\t5\tbridge,freq\t\t1\tcore\ttable:furniture@A1
heißen\tA1\tA1\tA1\t50\tverb\t\t7\tbridge,freq\t\t1\tcore\t
Kühlschrank\tA2\tA1\tA2\t2000\tnoun\tm\t11\tbridge\t\t1\tcore\t
doch\tA1\t\tA1\t30\tadverb,conjunction\t\t4\tfreq\t\t1\tcore\t
Münzprägeanstalt\tB2\tB2\t\t\tnoun\tf\t16\tbridge\t\t1\ttail\t
LKW\t\t\t\t\tnoun\t\t3\tfreq\tabbrev_or_digit\t0\t\t
"""


class CandidatesIngest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        shutil.copytree(PROJECT_ROOT / "languages", self.tmp / "languages")
        d = self.tmp / "data/derived/candidates"
        d.mkdir(parents=True)
        (d / "de.tsv").write_text(TSV, encoding="utf-8")
        cfg = yaml.safe_load((PROJECT_ROOT / "config.yaml").read_text(encoding="utf-8"))
        cfg["targets"]["de"]["pipeline_db"] = "build/pipeline_de.db"
        (self.tmp / "config.yaml").write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
        self.cfg = load_config(self.tmp / "config.yaml", root=self.tmp, target="de")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_adapter_reads_core_only(self):
        rows = list(get_adapter("candidates").read(self.tmp / "data/derived/candidates/de.tsv", "c"))
        self.assertEqual({r.headword for r in rows}, {"Tisch", "heißen", "Kühlschrank", "doch"})
        self.assertEqual(sorted(r.pos for r in rows if r.headword == "doch"), ["adverb", "conjunction"])

    def test_ingest_into_own_db(self):
        conn = db.connect(self.cfg.path("pipeline_db"))
        res = run_ingest(self.cfg, conn)
        self.assertEqual(res.lang, "de")
        self.assertEqual(res.words, 4)
        words = {r["lemma"]: r for r in conn.execute("SELECT * FROM words")}
        self.assertEqual(words["Tisch"]["game_length_ok"], 1)
        self.assertEqual(words["heißen"]["game_length_ok"], 1)       # HEISSEN, 7
        self.assertEqual(words["Kühlschrank"]["game_length_ok"], 0)
        self.assertEqual({r["lang"] for r in words.values()}, {"de"})
        self.assertTrue(str(self.cfg.path("pipeline_db")).endswith("pipeline_de.db"))
        conn.close()


if __name__ == "__main__":
    unittest.main()


class SingleRunLock(unittest.TestCase):
    """2026-10-19: two `run` processes on the same pipeline DB must not run at the same time."""

    def test_second_run_is_refused(self):
        import tempfile
        from pathlib import Path
        from wabeely.stages.run import RunLock, RunLocked
        d = Path(tempfile.mkdtemp())
        db_path = d / "pipeline_x.db"
        with RunLock(db_path):
            with self.assertRaises(RunLocked):
                with RunLock(db_path):
                    pass
        with RunLock(db_path):      # released after the first run ends
            pass

