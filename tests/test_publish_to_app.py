"""Decision 99: tools/publish_to_app.py makes a slim copy for the app (only what the app reads)."""

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import publish_to_app as pub  # noqa: E402
from wabeely.export_multi import multi_schema  # noqa: E402


class Slim(unittest.TestCase):
    def test_app_copy_keeps_only_what_the_app_reads(self):
        """concepts, hints, hint_types, unused senses columns, puzzles.quality and empty tables go; commonness, the
        gives_away / highlights columns and the references to senses stay."""
        p = Path(tempfile.mkdtemp()) / "c.db"
        c = sqlite3.connect(p)
        c.executescript(multi_schema())
        c.execute("INSERT INTO meta(key, value) VALUES ('content_version', 'x')")
        c.execute("INSERT INTO languages(code, name, name_en, alphabet, is_target, is_native) "
                  "VALUES ('en','English','English','abc',1,1)")
        c.execute("INSERT INTO concepts VALUES (1, 'en.x', 'x', NULL)")
        c.execute("INSERT INTO words(word_id, lang, lemma, play_form, freq_rank) VALUES (1,'en','x','X',1)")
        c.execute("INSERT INTO senses VALUES (7, 1, 1, 'x', 'noun', 'A1', 1, 0.5, NULL, 'active')")
        c.execute("INSERT INTO definitions(sense_id, lang, text, gives_away) VALUES (7, 'en', 'a thing', 1)")
        c.commit()
        c.close()
        self.assertFalse(pub.is_slim(p))
        pub.slim(p)
        self.assertTrue(pub.is_slim(p))
        c = sqlite3.connect(p)
        self.assertEqual([r[1] for r in c.execute("PRAGMA table_info(senses)")], pub.SENSES_KEEP)
        self.assertEqual(c.execute("SELECT commonness FROM senses WHERE sense_id=7").fetchone()[0], 0.5)
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertFalse(tables & set(pub.DROP_TABLES))
        self.assertNotIn("quality", [r[1] for r in c.execute("PRAGMA table_info(puzzles)")])
        self.assertIn("highlights", [r[1] for r in c.execute("PRAGMA table_info(examples)")])
        self.assertIn("REFERENCES senses(", c.execute("SELECT sql FROM sqlite_master WHERE name='definitions'").fetchone()[0])
        self.assertEqual(c.execute("PRAGMA foreign_key_check").fetchall(), [])
        self.assertEqual(c.execute("SELECT text, gives_away FROM definitions WHERE sense_id=7").fetchone(), ("a thing", 1))
        c.close()


class Blocklist(unittest.TestCase):
    """Decision 120: data/app_blocklist.csv is applied to the app copy only; IDs never change."""

    def make(self):
        p = Path(tempfile.mkdtemp()) / "c.db"
        c = sqlite3.connect(p)
        c.executescript(multi_schema())
        c.execute("INSERT INTO languages(code, name, name_en, alphabet, is_target, is_native) VALUES ('en','English','English','abc',1,1)")
        c.execute("INSERT INTO languages(code, name, name_en, alphabet, is_target, is_native) VALUES ('fr','Français','French','abc',0,1)")
        for i in (1, 2, 3):
            c.execute("INSERT INTO concepts VALUES (?, ?, 'x', NULL)", (i, f"en.{i}"))
        c.execute("INSERT INTO words(word_id, lang, lemma, play_form, freq_rank) VALUES (1,'en','bad','BAD',1)")
        c.execute("INSERT INTO words(word_id, lang, lemma, play_form, freq_rank) VALUES (2,'en','jerk','JERK',2)")
        c.execute("INSERT INTO senses VALUES (10, 1, 1, 'a', 'noun', 'B2', 1, 1, NULL, 'active')")
        c.execute("INSERT INTO senses VALUES (20, 2, 2, 'a', 'noun', 'B2', 1, 1, NULL, 'active')")
        c.execute("INSERT INTO senses VALUES (21, 2, 3, 'b', 'verb', 'B2', 1, 2, NULL, 'active')")
        for sid in (10, 20, 21):
            c.execute("INSERT INTO definitions(sense_id, lang, text) VALUES (?, 'en', 'd')", (sid,))
            c.execute("INSERT INTO examples(example_id, sense_id, lang, rank, text) VALUES (?, ?, 'fr', 1, ?)",
                      (sid, sid, f"ex {sid}"))
        for rank, text in enumerate(["connard", "salaud", "idiot"], 1):
            c.execute("INSERT INTO translations(sense_id, native_lang, rank, text) VALUES (20, 'fr', ?, ?)", (rank, text))
        c.execute("INSERT INTO translations(sense_id, native_lang, rank, text) VALUES (21, 'fr', 1, 'secouer')")
        c.execute("INSERT INTO puzzles(puzzle_id, lang, cefr, wheel, rows, cols, quality) VALUES (5, 'en', 'B2', 'BAD', 3, 3, 1)")
        c.execute("INSERT INTO puzzles(puzzle_id, lang, cefr, wheel, rows, cols, quality) VALUES (6, 'en', 'B2', 'JERK', 3, 3, 1)")
        c.execute("INSERT INTO puzzle_words VALUES (5, 10, 'BAD', 0, 0, 'across', 'target')")
        c.execute("INSERT INTO puzzle_words VALUES (6, 21, 'JERK', 0, 0, 'across', 'target')")
        c.execute("INSERT INTO puzzle_bonus_words VALUES (6, 1)")
        c.commit()
        c.close()
        return p

    ROWS = [dict(kind="sense", sense_id="10", lang="en", lemma="bad", text_lang="", text=""),
            dict(kind="translation", sense_id="20", lang="en", lemma="jerk", text_lang="fr", text="connard"),
            dict(kind="example", sense_id="20", lang="en", lemma="jerk", text_lang="fr", text="ex 20")]

    def test_removes_senses_puzzles_words_and_closes_rank_gaps(self):
        p = self.make()
        pub.slim(p)
        c = sqlite3.connect(p)
        rep = pub.apply_blocklist(c, self.ROWS)
        self.assertEqual(c.execute("SELECT count(*) FROM senses WHERE sense_id=10").fetchone()[0], 0)
        self.assertEqual(c.execute("SELECT puzzle_id FROM puzzles").fetchall(), [(6,)])     # puzzle 5 held sense 10
        self.assertEqual(c.execute("SELECT word_id FROM words").fetchall(), [(2,)])         # 'bad' had no sense left
        self.assertEqual(c.execute("SELECT count(*) FROM puzzle_bonus_words").fetchone()[0], 0)
        self.assertEqual(c.execute("SELECT rank, text FROM translations WHERE sense_id=20 ORDER BY rank").fetchall(),
                         [(1, "salaud"), (2, "idiot")])
        self.assertEqual(c.execute("SELECT text FROM examples ORDER BY sense_id").fetchall(), [("ex 21",)])
        self.assertEqual(sum(rep["senses"].values()), 1)
        self.assertEqual(c.execute("PRAGMA foreign_key_check").fetchall(), [])
        self.assertNotIn("level_role", [r[1] for r in c.execute("PRAGMA table_info(puzzle_words)")])
        self.assertNotIn("highlight_start", [r[1] for r in c.execute("PRAGMA table_info(examples)")])
        c.close()

    def test_stale_row_stops_the_publish(self):
        p = self.make()
        c = sqlite3.connect(p)
        with self.assertRaises(SystemExit):
            pub.apply_blocklist(c, [dict(kind="sense", sense_id="10", lang="en", lemma="good", text_lang="", text="")])
        with self.assertRaises(SystemExit):
            pub.apply_blocklist(c, [dict(kind="translation", sense_id="20", lang="en", lemma="jerk", text_lang="fr", text="nope")])
        c.close()

    def test_repo_blocklist_is_well_formed(self):
        rows = pub.read_blocklist()
        self.assertTrue(rows)
        for r in rows:
            self.assertIn(r["kind"], ("sense", "translation", "example"))
            self.assertTrue(r["sense_id"].isdigit() and r["lemma"] and r["category"] and r["reason"])


if __name__ == "__main__":
    unittest.main()
