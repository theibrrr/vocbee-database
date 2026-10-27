"""Puzzle stage (wabeely/puzzle/generate.py): rules, contract checks, frozen set → content.db."""

import sqlite3
import tempfile
import unittest
from pathlib import Path

from wabeely.export import CONTENT_SCHEMA
from wabeely.puzzle.generate import Rules, apply_puzzles, check_puzzle, generate, load_frozen, save_frozen

# Words that share the letters of WEATHER / TEACHER / HEATER, spread over A1 and A2.
WORDS = {
    "A1": ["weather", "water", "where", "three", "there", "heart", "heat", "hate", "tree", "tea", "eat", "ear",
           "hat", "art", "rat", "the", "here", "wet", "war", "raw", "teach", "teacher", "reach", "each", "cat",
           "car", "care", "race", "chat", "rate"],
    "A2": ["earth", "heater", "wheat", "cheat", "chart", "create", "react", "trace", "tear", "wear", "wreath"],
}


def make_content_db(path: Path) -> sqlite3.Connection:
    con = sqlite3.connect(path)
    con.executescript(CONTENT_SCHEMA)
    con.execute("INSERT INTO languages VALUES ('en','English','English','abcdefghijklmnopqrstuvwxyz',1,0)")
    con.execute("INSERT INTO languages VALUES ('tr','Türkçe','Turkish','abc',0,1)")
    sid = 0
    for level, words in WORDS.items():
        for w in words:
            sid += 1
            con.execute("INSERT INTO concepts (concept_id, concept_key, gloss_en) VALUES (?,?,?)", (sid, f"en.{w}.x", w))
            con.execute("INSERT INTO words (word_id, lang, lemma, play_form) VALUES (?,?,?,?)", (sid, "en", w, w.upper()))
            con.execute("INSERT INTO senses (sense_id, word_id, concept_id, sense_key, pos, cefr, game_eligible) "
                        "VALUES (?,?,?,?,?,?,1)", (sid, sid, sid, "x", "noun", level))
    # a function word must never be a grid word
    con.execute("INSERT INTO concepts (concept_id, concept_key, gloss_en) VALUES (999,'en.what.x','what')")
    con.execute("INSERT INTO words (word_id, lang, lemma, play_form) VALUES (999,'en','what','WHAT')")
    con.execute("INSERT INTO senses (sense_id, word_id, concept_id, sense_key, pos, cefr, game_eligible) "
                "VALUES (999,999,999,'x','determiner','A1',1)")
    con.execute("INSERT INTO meta VALUES ('counts', '{}')")
    con.commit()
    return con


class PuzzleGenerateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "content.db"
        self.con = make_content_db(self.db)
        self.rules = Rules(attempts=20)

    def tearDown(self):
        self.con.close()
        self.tmp.cleanup()

    def run_gen(self):
        return generate(self.con, "en", ["A1", "A2"], self.rules, blocklist=set(), log=lambda *_: None)

    def test_builds_puzzles_that_meet_the_contract(self):
        puzzles, stats = self.run_gen()
        self.assertGreater(len(puzzles), 0)
        for p in puzzles:
            self.assertEqual(check_puzzle(p, self.rules), [], p)
            self.assertIn(len(p["wheel"]), (5, 6, 7))
            self.assertTrue(4 <= len(p["words"]) <= 8)
            self.assertLessEqual(max(p["rows"], p["cols"]), 9)
            self.assertNotIn("WHAT", [w["answer"] for w in p["words"]])
        self.assertIn("A1", stats)

    def test_is_deterministic(self):
        a, _ = self.run_gen()
        b, _ = self.run_gen()
        self.assertEqual(a, b)

    def test_permanent_id_scheme_and_easy_first_order(self):
        puzzles, _ = self.run_gen()
        a1 = [p for p in puzzles if p["cefr"] == "A1"]
        self.assertEqual(a1[0]["puzzle_id"], 1_010_001)
        sizes = [(len(p["wheel"]), len(p["words"])) for p in a1]
        self.assertEqual(sizes, sorted(sizes))

    def test_a_word_is_used_at_most_three_times_per_level(self):
        puzzles, _ = self.run_gen()
        from collections import Counter
        for level in ("A1", "A2"):
            use = Counter(w["answer"] for p in puzzles if p["cefr"] == level for w in p["words"])
            self.assertLessEqual(max(use.values()), 3)

    def test_check_puzzle_catches_broken_grids(self):
        good = {"wheel": "WATERH", "rows": 1, "cols": 5, "words": [
            {"answer": "WATER", "row": 0, "col": 0, "direction": "across", "sense_id": 1, "level_role": "target"}]}
        self.assertIn("1 words", check_puzzle(good, self.rules))
        stray = {"wheel": "TEAHRW", "rows": 2, "cols": 5, "quality": 1, "words": [
            {"answer": "WATER", "row": 0, "col": 0, "direction": "across", "sense_id": 1, "level_role": "target"},
            {"answer": "HEAT", "row": 1, "col": 0, "direction": "across", "sense_id": 2, "level_role": "target"},
            {"answer": "TEA", "row": 0, "col": 2, "direction": "down", "sense_id": 3, "level_role": "target"},
            {"answer": "EAT", "row": 0, "col": 3, "direction": "down", "sense_id": 4, "level_role": "target"}]}
        problems = " ".join(check_puzzle(stray, self.rules))
        self.assertIn("stray letters", problems)

    def test_frozen_file_round_trip_into_content_db(self):
        puzzles, stats = self.run_gen()
        frozen = Path(self.tmp.name) / "en.json"
        save_frozen(frozen, "en", puzzles, stats, self.rules, "2026-10-17T00:00:00Z")
        data = load_frozen(frozen)
        result = apply_puzzles(self.con, "en", data["puzzles"])
        self.con.commit()
        self.assertEqual(result["written"], len(puzzles))
        self.assertEqual(self.con.execute("SELECT count(*) FROM puzzles").fetchone()[0], len(puzzles))
        # Applying again replaces, never duplicates.
        apply_puzzles(self.con, "en", data["puzzles"])
        self.assertEqual(self.con.execute("SELECT count(*) FROM puzzles").fetchone()[0], len(puzzles))
        self.assertEqual(self.con.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_puzzles_with_retired_senses_are_skipped(self):
        puzzles, _ = self.run_gen()
        sid = puzzles[0]["words"][0]["sense_id"]
        self.con.execute("UPDATE senses SET status = 'retired' WHERE sense_id = ?", (sid,))
        result = apply_puzzles(self.con, "en", puzzles)
        self.assertIn(puzzles[0]["puzzle_id"], result["skipped"])


if __name__ == "__main__":
    unittest.main()
