"""Decision 70: per-level puzzle rules (A1–A2 wheel ≤ 7, B1–C1 ≤ 9) and the long-word eligibility refresh."""

import json
import sqlite3
import sys
import tempfile
import unittest
from collections import Counter
from dataclasses import replace
from pathlib import Path

from wabeely.config import load_config
from wabeely.db import connect
from wabeely.puzzle.generate import Rules, check_puzzle, generate, rules_by_level

from tests.test_puzzle_generate import make_content_db

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import refresh_game_length  # noqa: E402

CFG = {
    "wheel_sizes": [5, 6, 7], "max_grid": 9, "max_uses_per_level": 5,
    "min_words": {5: 4, 6: 4, 7: 4, 8: 4, 9: 4}, "max_words": {5: 6, 6: 7, 7: 8, 8: 8, 9: 8},
    "borrow": {"lower_share": 0.25, "upper_share": 0.25},
    "per_puzzle": {"min_target_words": 2, "max_upper_words": 1},
    "levels": {
        "B1": {"wheel_sizes": [5, 6, 7, 8, 9]},
        "C1": {"wheel_sizes": [5, 6, 7, 8, 9], "borrow": {"lower_share": 0.5}, "per_puzzle": {"min_target_words": 1}},
    },
}


class LevelRules(unittest.TestCase):
    def test_level_overrides_merge_on_top_of_the_common_rules(self):
        r = rules_by_level(CFG, ["A1", "B1", "C1"])
        self.assertEqual(r["A1"].wheel_sizes, (5, 6, 7))
        self.assertEqual(r["B1"].wheel_sizes, (5, 6, 7, 8, 9))
        self.assertEqual(r["B1"].borrow_share, 0.25)
        self.assertEqual((r["C1"].borrow_share, r["C1"].min_target_words, r["C1"].max_upper_words), (0.5, 1, 1))
        self.assertEqual(r["C1"].max_uses_per_level, 5)
        self.assertEqual(r["C1"].max_for(9), 8)
        self.assertEqual(Rules.from_config(CFG), r["A1"])  # no level = the common rules

    def test_project_config(self):
        cfg = load_config(ROOT / "config.yaml", root=ROOT)
        self.assertEqual(cfg.word_max_len, 9)
        r = rules_by_level(cfg.raw["puzzle"], ["A1", "A2", "B1", "B2", "C1"])
        for lv in r:   # decision 70 (2026-10-20): every level up to 9 letters
            self.assertEqual(r[lv].wheel_sizes, (5, 6, 7, 8, 9))
        self.assertEqual((r["C1"].borrow_share, r["C1"].min_target_words), (0.5, 1))
        self.assertEqual((r["A1"].borrow_share, r["A1"].min_target_words), (0.25, 2))
        for lv in r:
            self.assertEqual(r[lv].max_dim, 9)
            self.assertLessEqual(max(dict(r[lv].max_words).values()), 8)  # app contract: 4–8 words

    def test_generate_uses_each_levels_wheel_sizes(self):
        with tempfile.TemporaryDirectory() as tmp:
            con = make_content_db(Path(tmp) / "content.db")
            base = Rules(attempts=20)
            rules = {"A1": replace(base, wheel_sizes=(5, 6)), "A2": base}
            puzzles, _ = generate(con, "en", ["A1", "A2"], rules, blocklist=set(), log=lambda *_: None)
            con.close()
        sizes = {lv: Counter(len(p["wheel"]) for p in puzzles if p["cefr"] == lv) for lv in ("A1", "A2")}
        self.assertTrue(sizes["A1"])
        self.assertLessEqual(max(sizes["A1"]), 6)
        self.assertIn(7, sizes["A2"])
        for p in puzzles:
            self.assertEqual(check_puzzle(p, rules[p["cefr"]]), [])


class RefreshGameLength(unittest.TestCase):
    def test_model_vote(self):
        yes, no = json.dumps({"game_eligible": True}), json.dumps({"game_eligible": False})
        self.assertTrue(refresh_game_length.model_vote("agreement", yes, yes, None))
        self.assertFalse(refresh_game_length.model_vote("agreement", yes, no, None))
        self.assertTrue(refresh_game_length.model_vote("arbiter", no, yes, yes))
        self.assertIsNone(refresh_game_length.model_vote("review", yes, yes, None))

    def test_long_words_get_the_models_vote_back(self):
        cfg = load_config(ROOT / "config.yaml", root=ROOT, target="de")
        yes, no = json.dumps({"game_eligible": True}), json.dumps({"game_eligible": False})
        with tempfile.TemporaryDirectory() as tmp:
            conn = connect(Path(tmp) / "p.db")
            rows = [  # lemma, length ok before, decided_by, vote a, vote b, arbiter
                ("Fußball", 0, "agreement", yes, yes, None),        # FUSSBALL: 8 letters → opens
                ("Abenteuer", 0, "arbiter", yes, no, yes),          # 9 letters, arbiter said yes
                ("Bürgermeister", 0, "agreement", yes, yes, None),  # 13 letters: still too long
                ("Grenze", 0, "agreement", no, yes, None),          # fits now, but the models said no
                ("Mitglied", 0, "review", yes, yes, None),          # Claude queue decided: untouched
            ]
            for i, (lemma, ok, by, a, b, arb) in enumerate(rows, start=1):
                conn.execute("INSERT INTO words (word_id, lang, lemma, pos_list, game_length_ok, created_at) "
                             "VALUES (?,?,?,?,?,'')", (i, "de", lemma, json.dumps([{"pos": "noun"}]), ok))
                conn.execute("INSERT INTO sense_candidates (candidate_id, word_id, sense_key, pos, gloss, origin, vote_a, "
                             "vote_b, arbiter, decided_by, status, game_eligible) VALUES (?,?,?,?,?,?,?,?,?,?,?,0)",
                             (i, i, "x", "noun", "x", "both", a, b, arb, by, "approved"))
                conn.execute("INSERT INTO senses (sense_id, word_id, candidate_id, sense_key, pos, gloss, cefr, "
                             "game_eligible) VALUES (?,?,?,?,?,?,?,0)", (i, i, i, "x", "noun", "x", "B1"))
            conn.commit()
            dry = refresh_game_length.refresh(conn, "de", cfg, dry_run=True)
            self.assertEqual(conn.execute("SELECT sum(game_eligible) FROM senses").fetchone()[0], 0)
            st = refresh_game_length.refresh(conn, "de", cfg)
            self.assertEqual(dry, st)
            ge = dict(conn.execute("SELECT w.lemma, s.game_eligible FROM senses s JOIN words w USING(word_id)").fetchall())
            ok = dict(conn.execute("SELECT lemma, game_length_ok FROM words").fetchall())
            cand = dict(conn.execute("SELECT word_id, game_eligible FROM sense_candidates").fetchall())
            conn.close()
        self.assertEqual(ge, {"Fußball": 1, "Abenteuer": 1, "Bürgermeister": 0, "Grenze": 0, "Mitglied": 0})
        self.assertEqual(ok["Bürgermeister"], 0)
        self.assertEqual(ok["Fußball"], 1)
        self.assertEqual(cand[1], 1)
        self.assertEqual((st["words_now_fit"], st["senses_eligible"], st["senses_kept_not_model_decision"]), (4, 2, 1))


if __name__ == "__main__":
    unittest.main()
