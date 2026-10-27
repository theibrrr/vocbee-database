import csv
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import yaml

from wabeely import db
from wabeely.config import PROJECT_ROOT, load_config
from wabeely.ingest import (
    R_ABBREVIATION,
    R_INVALID_CEFR,
    R_LEVEL_OUT_OF_SCOPE,
    R_MULTIWORD,
    R_NON_ALPHA,
    R_PROPER_NOUN,
    R_UNKNOWN_POS,
    build_candidates,
    normalize_headword,
    run_ingest,
)
from wabeely.lang import load_language
from wabeely.sources import RawEntry

EN = load_language("en")
TR = load_language("tr")
LEVELS = ["A1", "A2", "B1", "B2", "C1"]


class NormalizeHeadword(unittest.TestCase):
    def check(self, raw, lemma, variants=(), reason=None):
        r = normalize_headword(raw, EN)
        self.assertEqual((r.lemma, r.variants, r.reason), (lemma, tuple(variants), reason), raw)

    def test_plain(self):
        self.check("plate", "plate")

    def test_spelling_variants(self):
        self.check("color/colour", "color", ["colour"])
        self.check("emphasize/emphasize", "emphasize")

    def test_abbreviation_variants(self):
        self.check("a.m./A.M./am/AM", None, reason=R_ABBREVIATION)
        self.check("CD", None, reason=R_ABBREVIATION)
        self.check("Mr./Mr", None, reason=R_ABBREVIATION)
        self.check("doctor/Dr./Dr", "doctor")
        self.check("OK/okay", "okay")

    def test_multiword_and_hyphen(self):
        self.check("bus stop", None, reason=R_MULTIWORD)
        self.check("brother-in-law", None, reason=R_NON_ALPHA)
        self.check("check-in counter/check-in", None, reason=R_MULTIWORD)
        self.check("T-shirt/tee-shirt", None, reason=R_PROPER_NOUN)

    def test_proper_nouns(self):
        self.check("April", None, reason=R_PROPER_NOUN)
        self.check("I", None, reason=R_PROPER_NOUN)
        self.check("Internet/internet", "internet")

    def test_diacritics(self):
        self.check("cafe/café", "cafe")
        self.check("café", None, reason=R_NON_ALPHA)

    def test_turkish_case_rules(self):
        self.assertEqual(TR.lower("IŞIK"), "ışık")
        self.assertEqual(TR.lower("İNCİ"), "inci")
        self.assertEqual(TR.upper("ışık"), "IŞIK")
        self.assertEqual(TR.upper("inci"), "İNCİ")


class BuildCandidates(unittest.TestCase):
    def run_build(self, rows, levels=LEVELS):
        return build_candidates([(RawEntry("t", h, p, c), levels) for h, p, c in rows], EN)

    def test_variant_rows_merge_by_primary_lemma(self):
        cands, rej, merged = self.run_build([
            ("color/colour", "noun", "A2"),
            ("color/colour", "noun", "A1"),
        ])
        self.assertEqual(rej, [])
        self.assertEqual(merged, 1)
        c = cands[("color", "noun")]
        self.assertEqual(c.source_cefr, "A1")
        self.assertEqual(c.variants, ["colour"])
        self.assertEqual(len(c.provenance), 2)

    def test_uk_spelling_folds_into_us_primary(self):
        cands, _, merged = self.run_build([("center/centre", "noun", "A1"), ("centre", "noun", "C1")])
        self.assertEqual(set(cands), {("center", "noun")})
        self.assertEqual(merged, 1)
        self.assertEqual(cands[("center", "noun")].source_cefr, "A1")
        self.assertEqual(len(cands[("center", "noun")].provenance), 2)

    def test_exact_duplicate_merged(self):
        cands, _, merged = self.run_build([("light", "noun", "B1"), ("light", "noun", "A1")])
        self.assertEqual(merged, 1)
        self.assertEqual(cands[("light", "noun")].source_cefr, "A1")

    def test_same_lemma_different_pos_are_separate(self):
        cands, _, _ = self.run_build([("light", "noun", "A1"), ("light", "adjective", "A1")])
        self.assertEqual(set(cands), {("light", "noun"), ("light", "adjective")})

    def test_pos_normalisation(self):
        cands, _, _ = self.run_build([("be", "be-verb", "A1"), ("can", "modal auxiliary", "A1"),
                                      ("ten", "number", "A1")])
        self.assertEqual(set(cands), {("be", "verb"), ("can", "modal"), ("ten", "numeral")})

    def test_rejections(self):
        _, rej, _ = self.run_build([
            ("zenith", "noun", "C2"),
            ("thing", "noun", ""),
            ("thing", "gerund", "A1"),
            ("bus stop", "noun", "A1"),
        ])
        self.assertEqual([r.reason for r in rej],
                         [R_LEVEL_OUT_OF_SCOPE, R_INVALID_CEFR, R_UNKNOWN_POS, R_MULTIWORD])

    def test_source_level_filter(self):
        # a source restricted to C1 drops its A1 rows
        _, rej, _ = self.run_build([("dish", "noun", "A1")], levels=["C1"])
        self.assertEqual(rej[0].reason, R_LEVEL_OUT_OF_SCOPE)


class RunIngest(unittest.TestCase):
    """End-to-end on a temp project with a tiny CSV, plus a smoke test on the real file."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        shutil.copytree(PROJECT_ROOT / "languages", self.tmp / "languages")
        raw = self.tmp / "data/raw/cefrj"
        raw.mkdir(parents=True)
        with open(raw / "mini.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["headword", "pos", "CEFR", "CoreInventory 1", "CoreInventory 2", "Threshold"])
            for row in [("plate", "noun", "A2"), ("plate", "noun", "A1"), ("late", "adjective", "A1"),
                        ("go", "verb", "A1"), ("strawberry", "noun", "A2"), ("bus stop", "noun", "A1"),
                        ("April", "noun", "A1"), ("color/colour", "noun", "A1")]:
                w.writerow([*row, "", "", ""])
        (raw / "SOURCE.json").write_text(json.dumps({"url": "https://example.test", "license": "test"}))
        cfg = yaml.safe_load((PROJECT_ROOT / "config.yaml").read_text(encoding="utf-8"))
        cfg["sources"]["en"][0]["path"] = "data/raw/cefrj/mini.csv"
        cfg["sources"]["en"] = cfg["sources"]["en"][:1]  # only the mini CEFR-J file
        (self.tmp / "config.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
        self.cfg = load_config(self.tmp / "config.yaml", root=self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_ingest_and_idempotency(self):
        conn = db.connect(self.cfg.path("pipeline_db"))
        r1 = run_ingest(self.cfg, conn)
        self.assertEqual(r1.candidates, 5)          # plate, late, go, strawberry, color
        self.assertEqual(r1.new_lexemes, 5)
        self.assertEqual(r1.merged_duplicates, 1)
        self.assertEqual(r1.rejections_by_reason, {R_MULTIWORD: 1, R_PROPER_NOUN: 1})
        rows = {r["lemma"]: r for r in conn.execute("SELECT * FROM lexemes")}
        self.assertEqual(rows["plate"]["source_cefr"], "A1")
        self.assertEqual(rows["go"]["game_length_ok"], 0)          # too short for the wheel
        self.assertEqual(rows["strawberry"]["game_length_ok"], 0)  # too long, still in dictionary
        self.assertEqual(rows["late"]["game_length_ok"], 1)
        self.assertEqual(json.loads(rows["color"]["variants"]), ["colour"])
        ids1 = {r["lemma"]: r["lexeme_id"] for r in rows.values()}

        r2 = run_ingest(self.cfg, conn)
        self.assertEqual(r2.new_lexemes, 0)
        ids2 = {r["lemma"]: r["lexeme_id"] for r in conn.execute("SELECT * FROM lexemes")}
        self.assertEqual(ids1, ids2)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM ingest_rejections").fetchone()[0], 2)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM lexeme_sources").fetchone()[0], 6)
        pending = conn.execute("SELECT COUNT(*) FROM stage_status WHERE entity='word' AND stage='senses' "
                               "AND status='pending'").fetchone()[0]
        self.assertEqual(pending, 5)
        # v2: one word per written form; lexemes point to it
        words = {r["lemma"]: r for r in conn.execute("SELECT * FROM words")}
        self.assertEqual(set(words), {"plate", "late", "go", "strawberry", "color"})
        self.assertEqual(json.loads(words["plate"]["pos_list"]), [{"pos": "noun", "source_cefr": "A1"}])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM lexemes WHERE word_id IS NULL").fetchone()[0], 0)
        self.assertEqual(r2.new_words, 0)
        conn.close()

    def test_words_group_parts_of_speech(self):
        raw = self.tmp / "data/raw/cefrj/mini.csv"
        with open(raw, "a", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["late", "adverb", "A1", "", "", ""])
            w.writerow(["light", "verb", "B1", "", "", ""])
            w.writerow(["light", "noun", "A1", "", "", ""])
        conn = db.connect(self.cfg.path("pipeline_db"))
        res = run_ingest(self.cfg, conn)
        self.assertEqual(res.candidates, 8)
        self.assertEqual(res.words, 6)
        late = conn.execute("SELECT * FROM words WHERE lemma='late'").fetchone()
        self.assertEqual([p["pos"] for p in json.loads(late["pos_list"])], ["adjective", "adverb"])
        light = conn.execute("SELECT * FROM words WHERE lemma='light'").fetchone()
        self.assertEqual(json.loads(light["pos_list"]), [{"pos": "noun", "source_cefr": "A1"},
                                                         {"pos": "verb", "source_cefr": "B1"}])
        self.assertEqual(light["source_cefr"], "A1")
        self.assertEqual(conn.execute("SELECT COUNT(DISTINCT word_id) FROM lexemes WHERE lemma='late'").fetchone()[0], 1)
        conn.close()

    def test_v3_file_gets_new_columns(self):
        import sqlite3
        f = self.tmp / "v3.db"
        c = sqlite3.connect(f)
        c.execute("CREATE TABLE senses (sense_id INTEGER PRIMARY KEY, word_id INTEGER)")
        c.execute("CREATE TABLE sense_candidates (candidate_id INTEGER PRIMARY KEY, word_id INTEGER, sense_key TEXT)")
        c.commit()
        c.close()
        conn = db.connect(f)
        cols = {r[1] for r in conn.execute("PRAGMA table_info(sense_candidates)")}
        self.assertTrue({"fingerprint", "merged_into"} <= cols)
        conn.close()

    def test_old_schema_refused(self):
        import sqlite3
        old = self.tmp / "old.db"
        c = sqlite3.connect(old)
        c.execute("CREATE TABLE senses (sense_id INTEGER PRIMARY KEY, lexeme_id INTEGER)")
        c.commit()
        c.close()
        with self.assertRaises(db.OldSchemaError):
            db.connect(old)

    def test_real_cefrj_file(self):
        real = PROJECT_ROOT / "data/raw/cefrj/cefrj-vocabulary-profile-1.5.csv"
        if not real.exists():
            self.skipTest("CEFR-J raw file not downloaded")
        cfg = load_config(root=PROJECT_ROOT)
        cfg.raw["paths"]["pipeline_db"] = str(self.tmp / "real.db")
        conn = db.connect(cfg.path("pipeline_db"))
        res = run_ingest(cfg, conn)
        self.assertGreaterEqual(res.raw_rows, 7799)
        self.assertEqual(res.warnings, [])
        self.assertGreater(res.candidates, 7000)
        self.assertGreater(res.words, 6000)
        self.assertTrue({"A1", "A2", "B1", "B2"} <= set(res.by_level))
        self.assertNotIn("C2", res.by_level)
        for lemma, pos in [("bank", "noun"), ("light", "noun"), ("light", "adjective"), ("plate", "noun"),
                           ("late", "adjective"), ("match", "noun"), ("right", "adjective")]:
            self.assertIsNotNone(
                conn.execute("SELECT 1 FROM lexemes WHERE lemma=? AND pos=?", (lemma, pos)).fetchone(),
                f"{lemma}/{pos} missing")
        bad = conn.execute("SELECT lemma FROM lexemes WHERE lemma GLOB '*[^a-z]*'").fetchall()
        self.assertEqual(bad, [])
        conn.close()


if __name__ == "__main__":
    unittest.main()
