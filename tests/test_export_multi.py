"""Decision 65 (task 2 / G8–G9): several target databases → one content.db (dry run, fake providers)."""

import json
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path

import yaml

from wabeely import db
from wabeely.config import PROJECT_ROOT, load_config
from wabeely.export_multi import run_export_multi
from wabeely.ingest import run_ingest
from wabeely.llm import FakeProvider, provider_spec
from wabeely.puzzle.stage import run_puzzles_multi
from wabeely.stages.run import run_ai
from test_pipeline_e2e_multitarget import DATA, HEADER, make_responder


class ExportMulti(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        for d in ("languages", "prompts"):
            shutil.copytree(PROJECT_ROOT / d, self.tmp / d)
        cand = self.tmp / "data/derived/candidates"
        cand.mkdir(parents=True)
        for t in ("tr", "de"):
            rows = list(DATA[t]["rows"])
            lines = [HEADER] + [f"{l}\t{lv}\t{lv}\t{lv}\t{100 + i}\t{pos}\t{g}\t5\tbridge\t\t1\tcore\t\n"
                                for i, (l, lv, pos, g) in enumerate(rows)]
            (cand / f"{t}.tsv").write_text("".join(lines), encoding="utf-8")
        raw = yaml.safe_load((PROJECT_ROOT / "config.yaml").read_text(encoding="utf-8"))
        raw["run"]["concurrency"] = 1
        raw["export"]["targets"] = {"tr": {"natives": ["en"]}, "de": {"natives": ["en", "tr"]}}
        raw["export"]["upcoming"] = ["es", "de", "fr"]     # de has data: stays a real language (decision 76)
        (self.tmp / "config.yaml").write_text(yaml.safe_dump(raw, allow_unicode=True), encoding="utf-8")
        for t, natives in (("tr", ["en"]), ("de", ["en", "tr"])):
            cfg = load_config(self.tmp / "config.yaml", root=self.tmp, target=t)
            cfg.raw["languages"]["natives"] = natives
            conn = db.connect(cfg.path("pipeline_db"))
            run_ingest(cfg, conn)
            conn.close()
            providers = {r: FakeProvider(provider_spec(cfg, r), make_responder(t)) for r in ("deepseek", "openai", "arbiter")}
            self.assertEqual(run_ai(cfg, limit=None, yes=True, providers=providers), 0)
        # a word whose source disappears (renamed candidate) must not be exported
        conn = db.connect(load_config(self.tmp / "config.yaml", root=self.tmp, target="tr").path("pipeline_db"))
        with conn:
            conn.execute("DELETE FROM lexeme_sources WHERE lexeme_id IN (SELECT lexeme_id FROM lexemes WHERE lemma='kitap')")
        conn.close()
        self.cfg = load_config(self.tmp / "config.yaml", root=self.tmp)

    def test_hints_can_be_built_from_the_tables(self):
        """Decision 99: every hint row is the text of definitions / translations rank 1 / examples rank 1 (blanked at
        highlights), with the same gives_away, so the app can drop the hints table."""
        self.assertEqual(run_export_multi(self.cfg), 0)
        c = sqlite3.connect(self.tmp / "dist/content.db")
        n = 0
        for sid, kind, lang, text, ga in c.execute("SELECT sense_id, hint_type, lang, text, gives_away FROM hints").fetchall():
            if kind in ("definition", "native_definition"):
                row = c.execute("SELECT text, gives_away FROM definitions WHERE sense_id=? AND lang=?", (sid, lang)).fetchone()
            elif kind == "translation":
                row = c.execute("SELECT text, gives_away FROM translations WHERE sense_id=? AND native_lang=? AND rank=1",
                                (sid, lang)).fetchone()
            else:
                ex, spans, g = c.execute("SELECT text, highlights, gives_away FROM examples WHERE sense_id=? AND lang=? "
                                         "AND rank=1", (sid, lang)).fetchone()
                out, last = [], 0
                for part in spans.split(";"):
                    a, b = map(int, part.split("-"))
                    out += [ex[last:a], "____"]
                    last = b
                row = ("".join(out) + ex[last:], g)
            self.assertEqual(row, (text, ga), (kind, lang, text))
            n += 1
        self.assertGreater(n, 0)

    def test_one_content_db(self):
        self.assertEqual(run_export_multi(self.cfg), 0)
        c = sqlite3.connect(self.tmp / "dist/content.db")
        langs = {r[0]: (r[1], r[2]) for r in c.execute("SELECT code, is_target, is_native FROM languages")}
        self.assertEqual(langs, {"tr": (1, 1), "de": (1, 0), "en": (0, 1), "es": (0, 0), "fr": (0, 0)})
        # decision 76: "coming soon" languages come last (the app lists languages by rowid)
        order = [r[0] for r in c.execute("SELECT code FROM languages ORDER BY rowid")]
        self.assertEqual(order[-2:], ["es", "fr"])
        meta = dict(c.execute("SELECT key, value FROM meta"))
        self.assertEqual(json.loads(meta["upcoming_langs"]), ["es", "fr"])
        words = {r[0]: r for r in c.execute("SELECT lemma, lang, play_form, freq_rank FROM words")}
        self.assertNotIn("kitap", words)                                  # inactive word left out
        self.assertEqual(words["gelmek"][2], "GEL")                        # Turkish verb stem on the wheel
        self.assertEqual(words["Tisch"][1:], ("de", "TISCH", 100))         # freq_rank from the candidate list
        self.assertIsNone(words["yardım etmek"][2])                        # multiword: matching game only
        g = dict(c.execute("SELECT w.lemma, s.grammar FROM senses s JOIN words w USING(word_id)").fetchall())
        self.assertEqual(json.loads(g["Lampe"]), {"gender": "f"})
        for text, a, b in c.execute("SELECT text, highlight_start, highlight_end FROM examples"):
            self.assertIsNotNone(a, text)
        hl = c.execute("SELECT e.text, e.highlight_start, e.highlight_end FROM examples e JOIN senses s USING(sense_id) "
                       "JOIN words w USING(word_id) WHERE w.lemma='yardım etmek'").fetchone()
        self.assertEqual(hl[0][hl[1]:hl[2]], "yardım ettim")
        pairs = json.loads(dict(c.execute("SELECT key, value FROM meta").fetchall())["pairs"])
        got = {(p["native"], p["target"]): p["levels"] for p in pairs}
        self.assertEqual(set(got), {("en", "tr"), ("en", "de"), ("tr", "de")})
        # every pair has its translation hint
        self.assertEqual(c.execute("SELECT COUNT(*) FROM hints WHERE hint_type='translation' AND lang='tr'").fetchone()[0], 3)
        cz = c.execute("SELECT h.text FROM hints h JOIN senses s USING(sense_id) JOIN words w USING(word_id) "
                       "WHERE w.lemma='yardım etmek' AND h.hint_type='cloze'").fetchone()[0]
        self.assertEqual(cz, "Dün arkadaşıma ödevinde ____.")
        attrib = {r[0] for r in c.execute("SELECT source FROM attributions")}
        self.assertTrue({"tatoeba", "google_books_ngram", "wabeely"} <= attrib)
        self.assertNotIn("openjam", attrib)
        self.assertEqual(c.execute("PRAGMA foreign_key_check").fetchall(), [])
        c.close()
        # puzzle stage runs over every target (too few words for a puzzle here; no error, nothing frozen)
        self.assertEqual(run_puzzles_multi(self.cfg), 0)


if __name__ == "__main__":
    unittest.main()
