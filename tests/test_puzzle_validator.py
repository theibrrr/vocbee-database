"""Puzzle validator tests built around the AELPT reference example in CLAUDE.txt.

    0 1 2 3 4 5
0   P L A T E .
1   E . . E . .
2   T . L A T E
3   . . . . . A
4   . . . . . T
"""

import dataclasses
import unittest

from wabeely.lang import load_language
from wabeely.puzzle import BonusWord, Puzzle, PuzzleWord, SenseInfo, ValidationContext, validate_puzzle

EN = load_language("en")

# lexeme ids
PLATE, PET, TEA, LATE, EAT, TAPE, LEAP, PALE, TALE, EATS_NOUN = 1, 2, 3, 4, 5, 6, 7, 8, 9, 10

SENSES = {
    101: SenseInfo(101, PLATE, "plate", "A1", sense_key="dish"),
    102: SenseInfo(102, PLATE, "plate", "B1", sense_key="vehicle_number"),
    201: SenseInfo(201, PET, "pet", "A1", sense_key="animal"),
    301: SenseInfo(301, TEA, "tea", "A1", sense_key="drink"),
    401: SenseInfo(401, LATE, "late", "A1", sense_key="not_on_time"),
    402: SenseInfo(402, LATE, "late", "B2", sense_key="deceased"),
    501: SenseInfo(501, EAT, "eat", "A1", sense_key="consume_food"),
    601: SenseInfo(601, TAPE, "tape", "A2", sense_key="sticky_strip"),
    701: SenseInfo(701, LEAP, "leap", "B1", sense_key="jump"),
    801: SenseInfo(801, PALE, "pale", "B1", sense_key="light_in_colour"),
    802: SenseInfo(802, PALE, "pale", "B1", sense_key="not_game", game_eligible=False),
}

POOL = {"plate": PLATE, "pet": PET, "tea": TEA, "late": LATE, "eat": EAT,
        "tape": TAPE, "leap": LEAP, "pale": PALE, "tale": TALE}


def reference_puzzle() -> Puzzle:
    return Puzzle(
        target_lang="en", cefr="A1", wheel="AELPT", rows=5, cols=6,
        words=[
            PuzzleWord("PLATE", 0, 0, "across", sense_id=101),
            PuzzleWord("PET", 0, 0, "down", sense_id=201),
            PuzzleWord("TEA", 0, 3, "down", sense_id=301),
            PuzzleWord("LATE", 2, 2, "across", sense_id=401),
            PuzzleWord("EAT", 2, 5, "down", sense_id=501),
        ],
        bonus_words=[BonusWord("TAPE", TAPE), BonusWord("LEAP", LEAP),
                     BonusWord("PALE", PALE), BonusWord("TALE", TALE)],
    )


def ctx(**kw) -> ValidationContext:
    base = dict(lang=EN, senses=SENSES, pool=POOL)
    base.update(kw)
    return ValidationContext(**base)


def codes(p: Puzzle, c: ValidationContext | None = None) -> set[str]:
    return {i.code for i in validate_puzzle(p, c or ctx())}


def replace_word(p: Puzzle, idx: int, **changes) -> Puzzle:
    words = list(p.words)
    words[idx] = dataclasses.replace(words[idx], **changes)
    return dataclasses.replace(p, words=words)


class ReferenceExample(unittest.TestCase):
    def test_reference_is_valid(self):
        issues = validate_puzzle(reference_puzzle(), ctx())
        self.assertEqual(issues, [], "\n".join(map(str, issues)))

    def test_reference_renders_like_brief(self):
        self.assertEqual(reference_puzzle().render(), [
            "PLATE.",
            "E..E..",
            "T.LATE",
            ".....A",
            ".....T",
        ])

    def test_valid_without_sense_or_pool_context(self):
        p = reference_puzzle()
        p.words = [dataclasses.replace(w, cefr="A1") for w in p.words]
        self.assertEqual(validate_puzzle(p, ValidationContext(lang=EN)), [])

    def test_lowercase_input_is_accepted(self):
        p = reference_puzzle()
        p = dataclasses.replace(p, wheel="aelpt", words=[dataclasses.replace(w, answer=w.answer.lower()) for w in p.words])
        self.assertEqual(codes(p), set())


class SenseBinding(unittest.TestCase):
    def test_other_sense_of_same_lexeme_changes_level_role(self):
        # plate -> vehicle_number (B1) in an A1 puzzle is two levels up
        p = replace_word(reference_puzzle(), 0, sense_id=102)
        self.assertIn("level_not_neighbor", codes(p))

    def test_sense_of_different_lemma(self):
        p = replace_word(reference_puzzle(), 3, sense_id=101)  # LATE bound to plate/dish
        self.assertIn("sense_lemma_mismatch", codes(p))

    def test_unknown_sense(self):
        self.assertIn("unknown_sense", codes(replace_word(reference_puzzle(), 1, sense_id=999)))

    def test_not_game_eligible_sense(self):
        p = Puzzle("en", "B1", "ALEP", 1, 4, words=[PuzzleWord("PALE", 0, 0, "across", sense_id=802)])
        self.assertIn("sense_not_game_eligible", codes(p, ctx(require_complete_bonus=False)))


class GridRules(unittest.TestCase):
    def test_letter_conflict(self):
        # TEA moved one column left: its 'T' lands on PLATE's 'A'
        p = replace_word(reference_puzzle(), 2, col=2)
        self.assertIn("letter_conflict", codes(p))

    def test_disconnected_word(self):
        p = Puzzle("en", "A1", "AELPT", 3, 5, words=[
            PuzzleWord("PLATE", 0, 0, "across", sense_id=101),
            PuzzleWord("TEA", 2, 0, "across", sense_id=301),
        ])
        c = codes(p, ctx(require_complete_bonus=False))
        self.assertIn("disconnected", c)
        self.assertIn("grid_not_tight", c)  # row 1 empty

    def test_accidental_adjacent_run(self):
        # an extra across word squeezed into row 1 glues onto PET/TEA and forms runs that are not words
        p = reference_puzzle()
        p.words.append(PuzzleWord("TAPE", 1, 1, "across"))
        self.assertIn("invalid_run", codes(p))

    def test_word_must_be_whole_run(self):
        # EAT placed one row lower leaves 'E' of LATE directly above it: run "EEAT"
        p = dataclasses.replace(reference_puzzle(), rows=6)
        p = replace_word(p, 4, row=3)
        self.assertIn("invalid_run", codes(p))

    def test_out_of_bounds(self):
        self.assertIn("out_of_bounds", codes(dataclasses.replace(reference_puzzle(), cols=5)))

    def test_grid_not_tight(self):
        self.assertIn("grid_not_tight", codes(dataclasses.replace(reference_puzzle(), rows=6)))

    def test_bad_direction(self):
        self.assertIn("bad_direction", codes(replace_word(reference_puzzle(), 1, direction="diagonal")))


class WheelAndWordRules(unittest.TestCase):
    def test_wheel_must_match_longest_word(self):
        self.assertIn("wheel_size_mismatch", codes(dataclasses.replace(reference_puzzle(), wheel="AELPTS")))

    def test_repeated_letters_count(self):
        # "APPLE" needs two P's; wheel AELPT has one
        p = Puzzle("en", "A1", "AELPT", 1, 5, words=[PuzzleWord("APPLE", 0, 0, "across")])
        self.assertIn("word_not_in_wheel", codes(p, ValidationContext(lang=EN)))

    def test_word_too_long(self):
        p = Puzzle("en", "A1", "ABCDEFGH", 1, 8, words=[PuzzleWord("ABCDEFGH", 0, 0, "across", cefr="A1")])
        c = codes(p, ValidationContext(lang=EN))
        self.assertIn("word_length", c)
        self.assertIn("wheel_length", c)

    def test_non_alpha_word(self):
        p = Puzzle("en", "A1", "ABC", 1, 3, words=[PuzzleWord("A-B", 0, 0, "across", cefr="A1")])
        self.assertIn("word_charset", codes(p, ValidationContext(lang=EN)))

    def test_inflected_form_not_in_pool(self):
        p = Puzzle("en", "A1", "AEST", 1, 4, words=[PuzzleWord("EATS", 0, 0, "across", cefr="A1")])
        self.assertIn("not_in_pool", codes(p, ValidationContext(lang=EN, pool=POOL, require_complete_bonus=False)))

    def test_duplicate_answer(self):
        p = reference_puzzle()
        p.words.append(PuzzleWord("PET", 0, 0, "down", sense_id=201))
        self.assertIn("duplicate_answer", codes(p))


class LevelMix(unittest.TestCase):
    def _levels(self, levels, puzzle_level="A1", roles=None):
        p = reference_puzzle()
        p = dataclasses.replace(p, cefr=puzzle_level)
        p.words = [dataclasses.replace(w, cefr=lv, level_role=(roles[i] if roles else w.level_role))
                   for i, (w, lv) in enumerate(zip(p.words, levels))]
        return codes(p, ValidationContext(lang=EN))

    def test_a1_with_one_a2_upper_ok(self):
        self.assertEqual(self._levels(["A1", "A1", "A1", "A1", "A2"],
                                      roles=["target"] * 4 + ["upper"]), set())

    def test_two_upper_words_rejected(self):
        c = self._levels(["B1", "B1", "B1", "B2", "B2"], "B1", roles=["target"] * 3 + ["upper"] * 2)
        self.assertIn("too_many_upper", c)

    def test_lower_neighbor_allowed(self):
        c = self._levels(["B1", "B1", "B1", "B1", "A2"], "B1", roles=["target"] * 4 + ["lower"])
        self.assertEqual(c, set())

    def test_two_levels_below_rejected(self):
        c = self._levels(["B1", "B1", "B1", "B1", "A1"], "B1", roles=["target"] * 4 + ["lower"])
        self.assertIn("level_not_neighbor", c)

    def test_target_share_too_low(self):
        c = self._levels(["B1", "B1", "A2", "A2", "A2"], "B1", roles=["target"] * 2 + ["lower"] * 3)
        self.assertIn("target_share_too_low", c)

    def test_role_must_match_level(self):
        c = self._levels(["A1", "A1", "A1", "A1", "A2"])  # A2 marked target
        self.assertIn("role_mismatch", c)


class BonusWords(unittest.TestCase):
    def test_bonus_in_grid(self):
        p = reference_puzzle()
        p.bonus_words.append(BonusWord("PET", PET))
        self.assertIn("bonus_in_grid", codes(p))

    def test_bonus_not_in_pool(self):
        p = reference_puzzle()
        p.bonus_words.append(BonusWord("PEAT"))
        self.assertIn("bonus_not_in_pool", codes(p))

    def test_bonus_not_spellable(self):
        p = reference_puzzle()
        p.bonus_words.append(BonusWord("PEEL"))
        self.assertIn("bonus_not_in_wheel", codes(p))

    def test_bonus_incomplete(self):
        p = reference_puzzle()
        p.bonus_words = [b for b in p.bonus_words if b.word != "TALE"]
        self.assertIn("bonus_incomplete", codes(p))

    def test_bonus_only_counts_approved_pool(self):
        # Without TALE in the approved pool, listing it is an error and omitting it is fine.
        pool = {k: v for k, v in POOL.items() if k != "tale"}
        self.assertIn("bonus_not_in_pool", codes(reference_puzzle(), ctx(pool=pool)))
        p = reference_puzzle()
        p.bonus_words = [b for b in p.bonus_words if b.word != "TALE"]
        self.assertEqual(codes(p, ctx(pool=pool)), set())

    def test_bonus_lexeme_mismatch(self):
        p = reference_puzzle()
        p.bonus_words[0] = BonusWord("TAPE", LEAP)
        self.assertIn("bonus_lexeme_mismatch", codes(p))

    def test_duplicate_bonus(self):
        p = reference_puzzle()
        p.bonus_words.append(BonusWord("TAPE", TAPE))
        self.assertIn("duplicate_bonus", codes(p))


if __name__ == "__main__":
    unittest.main()
