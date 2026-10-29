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


if __name__ == "__main__":
    unittest.main()
