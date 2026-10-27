"""Per-language rules loaded from languages/<code>.yaml.

Nothing in the code base hard-codes a language: case folding, the game
alphabet and POS normalisation all come from these profiles."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml

from wabeely.config import PROJECT_ROOT

# Shared part-of-speech set (content.db senses.pos). A source that already uses these names needs no pos_map;
# "unknown" = the source gave no POS (the sense stage picks one).
COMMON_POS = frozenset({"noun", "verb", "adjective", "adverb", "pronoun", "preposition", "determiner", "conjunction",
                        "numeral", "modal", "interjection", "particle", "unknown"})


@dataclass(frozen=True)
class LanguageProfile:
    code: str
    name: str
    name_en: str
    alphabet: str
    lower_map: dict[str, str]
    upper_map: dict[str, str]
    pos_map: dict[str, str]
    blocked_forms: dict[str, list[str]] = field(default_factory=dict)
    extra_letters: str = ""
    # preferred spelling (en: American). words: exact; stems: prefix; ise_stems: prefix + e/i/a
    spelling_words: dict[str, str] = field(default_factory=dict)
    spelling_stems: dict[str, str] = field(default_factory=dict)
    spelling_ise_stems: dict[str, str] = field(default_factory=dict)
    # definitions of verbs start with this (en: "to "); empty = no rule
    verb_definition_prefix: str = ""
    # lemmas that get no senses/content at all (en: the articles a, an, the)
    content_skip: frozenset = frozenset()
    # decision 58 — wheel/grid form: letter map (fr é → e, de ß → ss), Turkish verb stems (gelmek → GEL)
    play_map: dict[str, str] = field(default_factory=dict)
    verb_strip_suffixes: tuple[str, ...] = ()
    # German: nouns are written with a capital letter, so a capital does not mean a proper noun
    nouns_capitalized: bool = False
    # punctuation allowed inside a lemma (fr peut-être, aujourd'hui; de E-Mail); such words never go on the wheel
    lemma_punct: str = ""
    # prompt texts (decision 62): `prompt` when this is the target language, `translation` when it is the native one
    # verb definition shape (decision 63): tr/de end with an infinitive, es/fr start with one
    verb_def_last_endings: tuple[str, ...] = ()
    verb_def_first_endings: tuple[str, ...] = ()
    # nouns carry a grammatical gender (de m/f/n, es/fr m/f) → senses.grammar {"gender": …}
    has_gender: bool = False
    prompt: dict = field(default_factory=dict, compare=False, hash=False)
    translation: dict = field(default_factory=dict, compare=False, hash=False)

    def lower(self, text: str) -> str:
        return "".join(self.lower_map.get(ch, ch.lower()) for ch in text)

    def upper(self, text: str) -> str:
        return "".join(self.upper_map.get(ch, ch.upper()) for ch in text)

    def is_game_word(self, word: str, min_len: int, max_len: int) -> bool:
        """True if `word` (already lower-cased) fits on the wheel/grid."""
        return min_len <= len(word) <= max_len and all(ch in self.alphabet for ch in word)

    def text_chars_ok(self, text: str) -> bool:
        """Free text (e.g. a translation) uses only this language's letters,
        extra letters, spaces, hyphens and apostrophes."""
        allowed = set(self.alphabet) | set(self.extra_letters) | set(" -'’")
        return all(ch in allowed for ch in self.lower(text))

    def only_alphabet(self, word: str) -> bool:
        return bool(word) and all(ch in self.alphabet for ch in word)

    def lemma_chars_ok(self, word: str) -> bool:
        """A dictionary lemma may use the alphabet, the extra letters (ß, é, â …) and mapped letters."""
        allowed = set(self.alphabet) | set(self.extra_letters) | set(self.play_map)
        w = "".join(ch for ch in self.lower(word) if ch not in self.lemma_punct)
        return bool(w) and all(ch in allowed for ch in w)

    def play_form(self, lemma: str, pos: set[str] | frozenset[str] | tuple = (), min_len: int = 3,
                  max_len: int = 7) -> str | None:
        """Upper-case wheel/grid form (content.db words.play_form), None if it does not fit the wheel.
        fr café → CAFE, de heißen → HEISSEN, es mañana → MAÑANA, tr gelmek (verb) → GEL."""
        if not lemma or " " in lemma or "-" in lemma or "'" in lemma or "’" in lemma:
            return None
        w = self.lower(lemma)
        if self.verb_strip_suffixes and "verb" in pos:
            for suf in self.verb_strip_suffixes:
                if w.endswith(suf) and len(w) > len(suf):
                    w = w[: -len(suf)]
                    break
        w = "".join(self.play_map.get(ch, ch) for ch in w)
        if not (min_len <= len(w) <= max_len) or not all(ch in self.alphabet for ch in w):
            return None
        return self.upper(w)

    def word_play(self, lemma: str, sense_pos: list[str], min_len: int = 3,
                  max_len: int = 7) -> tuple[str | None, set[str]]:
        """play_form of a WORD whose senses have these POS (most common sense first), and the POS whose senses
        may go on the wheel with it. Turkish verbs show the stem (gelmek → GEL), nouns the full word
        (kaymak 'cream' → KAYMAK): a word with both readings uses the most common sense's reading, and the
        senses of the other reading are not game-eligible (they stay in the matching game)."""
        if not sense_pos:
            return self.play_form(lemma, (), min_len, max_len), set()
        main_is_verb = sense_pos[0] == "verb"
        strips = bool(self.verb_strip_suffixes) and self.play_form(lemma, {"verb"}, min_len, max_len) !=             self.play_form(lemma, (), min_len, max_len)
        if not strips:
            return self.play_form(lemma, set(sense_pos), min_len, max_len), set(sense_pos)
        if main_is_verb:
            return self.play_form(lemma, {"verb"}, min_len, max_len), {"verb"}
        return self.play_form(lemma, (), min_len, max_len), set(sense_pos) - {"verb"}

    def normalize_pos(self, pos: str) -> str | None:
        p = pos.strip().lower()
        return self.pos_map.get(p) or (p if p in COMMON_POS else None)

    def letters(self, word: str) -> Counter:
        return Counter(self.lower(word))

    def preferred_spelling(self, token: str) -> str | None:
        """US form of a British-spelled token ('organisation' -> 'organization'), else None."""
        t = token.lower()
        if t in self.spelling_words:
            return self.spelling_words[t]
        for uk, us in self.spelling_stems.items():
            if t.startswith(uk):
                return us + t[len(uk):]
        for uk, us in self.spelling_ise_stems.items():
            if t.startswith(uk) and len(t) > len(uk) and t[len(uk)] in "eia":
                return us + t[len(uk):]
        return None


def load_language(code: str, languages_dir: Path | None = None) -> LanguageProfile:
    return _load(code, str(languages_dir or PROJECT_ROOT / "languages"))


@lru_cache(maxsize=None)
def _load(code: str, languages_dir: str) -> LanguageProfile:
    with open(Path(languages_dir) / f"{code}.yaml", encoding="utf-8") as f:
        d = yaml.safe_load(f)
    case_map = d.get("case_map") or {}
    return LanguageProfile(
        code=d["code"],
        name=d["name"],
        name_en=d.get("name_en", d["name"]),
        alphabet=d["alphabet"],
        lower_map=dict(case_map.get("lower") or {}),
        upper_map=dict(case_map.get("upper") or {}),
        pos_map={k.lower(): v for k, v in (d.get("pos_map") or {}).items()},
        blocked_forms={k: list(v) for k, v in (d.get("blocked_forms") or {}).items()},
        extra_letters=d.get("extra_letters") or "",
        spelling_words={k.lower(): v for k, v in ((d.get("spelling") or {}).get("words") or {}).items()},
        spelling_stems={k.lower(): v for k, v in ((d.get("spelling") or {}).get("stems") or {}).items()},
        spelling_ise_stems={k.lower(): v for k, v in ((d.get("spelling") or {}).get("ise_stems") or {}).items()},
        verb_definition_prefix=str((d.get("definition") or {}).get("verb_prefix") or ""),
        content_skip=frozenset(str(w).lower() for w in (d.get("content_skip") or [])),
        play_map={**((d.get("play") or {}).get("map") or {}), **((d.get("play") or {}).get("map_extra") or {})},
        verb_strip_suffixes=tuple((d.get("play") or {}).get("verb_strip_suffixes") or ()),
        nouns_capitalized=bool(d.get("nouns_capitalized", False)),
        lemma_punct=str(d.get("lemma_punct") or ""),
        verb_def_last_endings=tuple((d.get("definition") or {}).get("verb_last_endings") or ()),
        verb_def_first_endings=tuple((d.get("definition") or {}).get("verb_first_endings") or ()),
        has_gender=bool((d.get("grammar") or {}).get("gender", False)),
        prompt=dict(d.get("prompt") or {}),
        translation=dict(d.get("translation") or {}),
    )
