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


if __name__ == "__main__":
    unittest.main()
