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

    def test_puzzles_with_ineligible_senses_are_skipped(self):
        puzzles, _ = self.run_gen()
        sid = puzzles[0]["words"][0]["sense_id"]
        self.con.execute("UPDATE senses SET game_eligible=0 WHERE sense_id=?", (sid,))
        self.assertIn(puzzles[0]["puzzle_id"], apply_puzzles(self.con, "en", puzzles)["skipped"])

    def test_repair_preserves_good_payloads_and_never_reuses_retired_ids(self):
        import copy
        from wabeely.puzzle.repair import repair_frozen
        puzzles, _ = self.run_gen()
        good = puzzles[0]
        bad = copy.deepcopy(puzzles[1])
        bad["words"][0]["sense_id"] = 99999
        frozen = {"puzzles": [good, bad], "retired_puzzle_ids": [1_010_900, 1_020_900]}
        rules = {lv: self.rules for lv in ("A1", "A2")}
        fixed, report = repair_frozen(self.con, "en", frozen, rules, [], set())
        self.assertEqual(report["retired"], [bad["puzzle_id"]])
        self.assertIn("missing sense", report["retired_reasons"][str(bad["puzzle_id"])])
        self.assertEqual(report["reason_counts"]["missing sense"], 1)
        self.assertEqual(len(fixed["puzzles"]), 2)
        self.assertIn(good, fixed["puzzles"])
        self.assertGreater(report["created"][0], 1_010_900)
        self.assertTrue(set(report["created"]).isdisjoint(fixed["retired_puzzle_ids"]))
        second, again = repair_frozen(self.con, "en", fixed, rules, [], set())
        self.assertEqual(second, fixed)
        self.assertEqual(again["created"], [])

    def test_missing_bonus_is_removed_without_retiring_a_healthy_grid(self):
        import copy
        from wabeely.puzzle.repair import repair_frozen
        original, _ = self.run_gen()
        puzzles = copy.deepcopy(original)
        puzzles[0]["bonus_word_ids"].append(999999)
        fixed, report = repair_frozen(self.con, "en", {"puzzles": puzzles},
                                      {lv: self.rules for lv in ("A1", "A2")}, [], set())
        self.assertEqual(report["retired"], [])
        self.assertEqual(report["created"], [])
        self.assertEqual(report["bonus_updates"][str(puzzles[0]["puzzle_id"])], [999999])
        self.assertEqual(fixed["puzzles"], original)
        self.assertIn(999999, puzzles[0]["bonus_word_ids"])
        again, unchanged = repair_frozen(self.con, "en", fixed,
                                        {lv: self.rules for lv in ("A1", "A2")}, [], set())
        self.assertEqual(again, fixed)
        self.assertEqual(unchanged["retired"], [])

    def test_shortfall_requires_explicit_opt_in_and_preserves_good_grids(self):
        import copy
        from unittest.mock import patch
        from wabeely.puzzle.repair import repair_frozen
        puzzles, _ = self.run_gen()
        bad = copy.deepcopy(puzzles[1])
        bad["words"][0]["sense_id"] = 99999
        frozen = {"puzzles": [puzzles[0], bad]}
        rules = {lv: self.rules for lv in ("A1", "A2")}
        with patch("wabeely.puzzle.repair.build_level", return_value=([], {})):
            with self.assertRaises(ValueError):
                repair_frozen(self.con, "en", frozen, rules, [], set())
            fixed, report = repair_frozen(self.con, "en", frozen, rules, [], set(), allow_shortfall=True)
        self.assertEqual(fixed["puzzles"], [puzzles[0]])
        self.assertEqual(report["unfilled"], {bad["cefr"]: 1})
        self.assertIn(bad["puzzle_id"], fixed["retired_puzzle_ids"])
        self.assertEqual(report["created"], [])
        self.assertEqual(frozen["puzzles"][1], bad)

    def test_repair_retries_layout_order_without_relaxing_rules(self):
        import copy
        from unittest.mock import patch
        from wabeely.puzzle.generate import build_level
        from wabeely.puzzle.repair import repair_frozen
        puzzles, _ = self.run_gen()
        bad = copy.deepcopy(puzzles[1])
        bad["words"][0]["sense_id"] = 99999
        calls = []

        def first_attempt_fails(*args, **kwargs):
            calls.append(args[3])
            return ([], {}) if len(calls) == 1 else build_level(*args, **kwargs)

        with patch("wabeely.puzzle.repair.build_level", side_effect=first_attempt_fails):
            fixed, report = repair_frozen(self.con, "en", {"puzzles": [puzzles[0], bad]},
                                          {lv: self.rules for lv in ("A1", "A2")}, [], set())
        self.assertGreaterEqual(len(calls), 2)
        self.assertEqual(calls[1].seed, calls[0].seed + 1)
        self.assertEqual(calls[1].max_uses_per_level, calls[0].max_uses_per_level)
        self.assertEqual(calls[1].max_dim, calls[0].max_dim)
        self.assertIn(puzzles[0], fixed["puzzles"])
        self.assertEqual(len(report["created"]), 1)

    def test_repair_generation_respects_preserved_word_usage(self):
        from collections import Counter
        from wabeely.puzzle.generate import build_level, load_entries
        puzzles, _ = self.run_gen()
        kept = next(p for p in puzzles if p["cefr"] == "A1")
        generated, _ = build_level("A1", load_entries(self.con, "en", set()), ["A1", "A2"],
                                   self.rules, "en", {}, preserved=[kept], max_new=2)
        self.assertLessEqual(len(generated), 2)
        usage = Counter(w["answer"] for p in [kept] + generated for w in p["words"])
        self.assertLessEqual(max(usage.values()), self.rules.max_uses_per_level)


if __name__ == "__main__":
    unittest.main()
