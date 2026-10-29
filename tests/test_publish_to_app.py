"""Decision 90: tools/publish_to_app.py reads the app's HintType enum (plain or enhanced) before copying."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import publish_to_app as pub  # noqa: E402


def app_with(enum_src: str) -> Path:
    app = Path(tempfile.mkdtemp())
    f = app / "lib" / "data" / "content" / "game_models.dart"
    f.parent.mkdir(parents=True)
    f.write_text(f"class X {{}}\n\n{enum_src}\n", encoding="utf-8")
    return app


class AppHintTypes(unittest.TestCase):
    def test_plain_enum(self):
        self.assertEqual(pub.app_hint_types(app_with("enum HintType { definition, translation, cloze }")),
                         {"definition", "translation", "cloze"})

    def test_enhanced_enum_with_comments_and_methods(self):
        src = ("enum HintType {\n  definition,\n  translation, // old step\n  cloze,\n  nativeDefinition,\n"
               "  nativeCloze;\n\n  static HintType? fromDb(String n) => values.asNameMap()[n];\n"
               "  bool get inNative => this == translation;\n}")
        self.assertEqual(pub.app_hint_types(app_with(src)),
                         {"definition", "translation", "cloze", "nativeDefinition", "nativeCloze"})

    def test_missing_file(self):
        self.assertIsNone(pub.app_hint_types(Path(tempfile.mkdtemp())))

    def test_skips_unknown_hints(self):
        app = app_with("enum HintType { definition }")
        repo = app / "lib" / "data" / "content" / "game_content_repository.dart"
        repo.write_text("HintType.values.byName(r['hint_type'] as String)", encoding="utf-8")
        self.assertFalse(pub.app_skips_unknown_hints(app))
        repo.write_text("final known = HintType.values.asNameMap();", encoding="utf-8")
        self.assertTrue(pub.app_skips_unknown_hints(app))


class Slim(unittest.TestCase):
    def test_app_copy_drops_what_the_app_does_not_read(self):
        """Decision 99: concepts, unused senses columns, puzzles.quality, hint_types.strength, empty tables go;
        the rest (and the references to senses) stays."""
        import sqlite3
        from wabeely.export_multi import multi_schema
        p = Path(tempfile.mkdtemp()) / "c.db"
        c = sqlite3.connect(p)
        c.executescript(multi_schema())
        c.execute("INSERT INTO languages(code, name, name_en, alphabet, is_target, is_native) VALUES ('en','English','English','abc',1,1)")
        c.execute("INSERT INTO concepts VALUES (1, 'en.x', 'x', NULL)")
        c.execute("INSERT INTO words(word_id, lang, lemma, play_form, freq_rank) VALUES (1,'en','x','X',1)")
        c.execute("INSERT INTO senses VALUES (7, 1, 1, 'x', 'noun', 'A1', 1, 1.0, NULL, 'active')")
        c.execute("INSERT INTO definitions(sense_id, lang, text) VALUES (7, 'en', 'a thing')")
        c.commit()
        c.close()
        self.assertFalse(pub.is_slim(p))
        pub.slim(p)
        self.assertTrue(pub.is_slim(p))
        c = sqlite3.connect(p)
        self.assertEqual([r[1] for r in c.execute("PRAGMA table_info(senses)")],
                         ["sense_id", "word_id", "pos", "cefr", "grammar", "status"])
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertFalse(tables & {"concepts", "curricula", "curriculum_items", "example_translations"})
        self.assertNotIn("quality", [r[1] for r in c.execute("PRAGMA table_info(puzzles)")])
        self.assertIn("REFERENCES senses(", c.execute("SELECT sql FROM sqlite_master WHERE name='definitions'").fetchone()[0])
        self.assertEqual(c.execute("PRAGMA foreign_key_check").fetchall(), [])
        self.assertEqual(c.execute("SELECT text FROM definitions WHERE sense_id=7").fetchone()[0], "a thing")
        c.close()


if __name__ == "__main__":
    unittest.main()
