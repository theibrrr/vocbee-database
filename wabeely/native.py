"""Native-language definition and example sentence of a sense (decision 90).

Hint ladder in the app: target definition → target example (cloze) → native definition → native example → reveal.
The native texts live in the pipeline DB like the target ones (definitions / examples with lang = <native>); the
row in `native_content` records the fingerprint of the source they were written from. The source is what the
generator sees: the target definition, the target example, the part of speech and the native equivalents (the
native example contains one of them). When any of these changes the native texts are stale: export leaves them
out and `stale_or_missing` lists them for a new run.

The free checks below run on every generated or hand-written native text (apply-fixes too); they are the native
counterparts of checks.check_definition / check_example.
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import unicodedata
from datetime import datetime, timezone

from wabeely import checks
from wabeely.lang import LanguageProfile

FLAGS = ("source", "grammar", "idiom", "ambiguous", "unverifiable")   # source: v4, the target text is wrong

# Frequent function words per language, for the wrong-language check (short texts: a handful of hits decides).
STOPWORDS = {
    "en": {"the", "a", "an", "of", "to", "and", "is", "are", "was", "in", "on", "that", "with", "for", "it", "you",
           "he", "she", "they", "we", "this", "at", "by", "from", "or", "something", "someone", "his", "her", "my",
           "be", "not", "very", "when", "who", "which", "has", "have", "your", "their", "into"},
    "tr": {"bir", "ve", "bu", "için", "ile", "da", "de", "çok", "olan", "gibi", "ne", "o", "ben", "sen", "biz",
           "onu", "bunu", "şey", "kişi", "her", "daha", "en", "ama", "veya", "ya", "kadar", "sonra", "önce",
           "olarak", "değil", "mi", "mı", "mu", "mü", "yapmak", "etmek", "olmak", "birinin", "şeyi"},
    "de": {"der", "die", "das", "und", "ist", "ein", "eine", "einen", "einem", "einer", "nicht", "zu", "mit", "von",
           "auf", "für", "sich", "den", "dem", "des", "im", "es", "ich", "wir", "sie", "er", "etwas", "jemand",
           "jemanden", "jemandem", "oder", "wenn", "sehr", "auch", "hat", "war", "dass", "aus", "bei", "nach"},
    "es": {"el", "la", "los", "las", "un", "una", "de", "del", "y", "que", "en", "es", "por", "para", "con", "se",
           "su", "al", "lo", "no", "muy", "algo", "alguien", "persona", "cuando", "como", "pero", "mi", "tu", "yo",
           "este", "esta", "hay", "está", "son", "fue", "más", "o", "sus", "nos"},
    "fr": {"le", "la", "les", "un", "une", "de", "des", "du", "et", "que", "qui", "en", "est", "pour", "avec",
           "se", "sur", "au", "aux", "ne", "pas", "très", "quelque", "chose", "quelqu'un", "personne", "dans",
           "il", "elle", "je", "nous", "vous", "ils", "ce", "cette", "son", "sa", "ses", "mon", "ou", "plus",
           "mais", "être", "avoir", "c'est", "n'est", "qu'il", "j'ai", "aussi", "leur", "même"},
}

# Articles, prepositions, conjunctions: an equivalent made only of these cannot be looked for in a sentence.
FUNCTION_WORDS = {
    "en": {"the", "a", "an", "of", "to", "and", "or", "in", "on", "at", "by", "for", "from", "with", "as"},
    "tr": {"ve", "ile", "de", "da", "için", "gibi", "ama", "veya", "ya", "ki", "mi", "mı", "mu", "mü"},
    "de": {"der", "die", "das", "ein", "eine", "und", "oder", "zu", "mit", "von", "auf", "für", "in", "an", "bei",
           "nach", "aus", "um"},
    "es": {"el", "la", "los", "las", "un", "una", "de", "del", "y", "o", "en", "por", "para", "con", "a", "al", "lo"},
    "fr": {"le", "la", "les", "un", "une", "de", "des", "du", "et", "ou", "en", "pour", "avec", "à", "au", "aux",
           "dans", "sur", "par", "ne"},
}

PLACEHOLDERS = {
    "en": {"someone", "someone's", "somebody", "something", "sb", "sth", "one's", "oneself"},
    "tr": {"birini", "birine", "birinin", "biriyle", "birisi", "kendini"},
    "de": {"jemanden", "jemandem", "jemandes", "etwas", "jdn", "jdm", "etw"},
    "es": {"alguien", "algo", "a"},
    "fr": {"quelqu'un", "quelque", "chose", "qqn", "qqch"},
}

_LEADING = {"en": r"^to\s+(?=\S)", "de": r"^sich\s+(?=\S)", "fr": r"^(se\s+|s')(?=\S)"}

_AFFIX = re.compile(r"^[-…]|[-…]$|\.\.\.")


# content.db: a native example has no ID registry key (252k more lines); its ID is derived from the sense ID.
NATIVE_LANG_INDEX = {"en": 1, "tr": 2, "de": 3, "es": 4, "fr": 5}
NATIVE_EXAMPLE_BASE = 1_000_000_000


def native_example_id(sense_id: int, native: str) -> int:
    assert sense_id < NATIVE_EXAMPLE_BASE
    return NATIVE_LANG_INDEX[native] * NATIVE_EXAMPLE_BASE + sense_id


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ── fingerprint ─────────────────────────────────────────────────────────────────────────────────────────────

def fingerprint(definition: str, example: str, pos: str, translations: list[str]) -> str:
    """translations: the native equivalents, primary first (their order matters: the primary goes in the example)."""
    blob = json.dumps({"d": " ".join(definition.split()), "e": " ".join(example.split()), "p": pos,
                       "t": [" ".join(t.split()) for t in translations]}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()[:16]


def native_translations(conn: sqlite3.Connection, sense_id: int, native: str) -> list[str]:
    return [t for (t,) in conn.execute(
        "SELECT text FROM translations WHERE sense_id=? AND lang=? ORDER BY is_primary DESC, rowid", (sense_id, native))]


def source_fingerprint(conn: sqlite3.Connection, sense_id: int, target: str, native: str) -> str | None:
    """None if the sense has no target definition / example or no native equivalent yet."""
    d = conn.execute("SELECT text FROM definitions WHERE sense_id=? AND lang=?", (sense_id, target)).fetchone()
    e = conn.execute("SELECT text FROM examples WHERE sense_id=? AND lang=? ORDER BY example_id",
                     (sense_id, target)).fetchone()
    p = conn.execute("SELECT pos FROM senses WHERE sense_id=?", (sense_id,)).fetchone()
    trs = native_translations(conn, sense_id, native)
    if not (d and e and p and trs):
        return None
    return fingerprint(d[0], e[0], p[0], trs)


def current(conn: sqlite3.Connection, sense_id: int, target: str, native: str) -> dict | None:
    """The native definition + example if they exist and were written from the current source; else None."""
    row = conn.execute("SELECT * FROM native_content WHERE sense_id=? AND lang=?", (sense_id, native)).fetchone()
    if row is None or row["src_hash"] != source_fingerprint(conn, sense_id, target, native):
        return None
    d = conn.execute("SELECT text FROM definitions WHERE sense_id=? AND lang=?", (sense_id, native)).fetchone()
    e = conn.execute("SELECT text, form_used FROM examples WHERE sense_id=? AND lang=? ORDER BY example_id",
                     (sense_id, native)).fetchone()
    if not (d and e):
        return None
    return {"definition": d[0], "example": e[0], "form_used": e[1], "flag": row["flag"],
            "flag_reason": row["flag_reason"]}


def stale_or_missing(conn: sqlite3.Connection, target: str, natives: list[str]) -> dict[str, dict[str, list[int]]]:
    """Senses whose content stage is done, per native: {"missing": [...], "stale": [...]}."""
    sids = [r[0] for r in conn.execute(
        """SELECT s.sense_id FROM senses s JOIN words w USING(word_id) JOIN stage_status st
             ON st.entity='sense' AND st.entity_id=s.sense_id AND st.stage='content' AND st.status='done'
           WHERE w.lang=? ORDER BY s.sense_id""", (target,))]
    have = {(r[0], r[1]): r[2] for r in conn.execute("SELECT sense_id, lang, src_hash FROM native_content")}
    out = {n: {"missing": [], "stale": []} for n in natives}
    for sid in sids:
        for n in natives:
            fp = source_fingerprint(conn, sid, target, n)
            if fp is None:
                continue
            h = have.get((sid, n))
            if h is None:
                out[n]["missing"].append(sid)
            elif h != fp:
                out[n]["stale"].append(sid)
    return out


def record(conn: sqlite3.Connection, sense_id: int, target: str, native: str, *, definition: str | None,
           example: str | None, form_used: str | None, decided_by: str, flag: str | None = None,
           flag_reason: str | None = None, keep_flag: bool = False) -> None:
    """Write the native texts (None = leave that one as it is) and stamp them with the current source fingerprint.
    The caller commits."""
    if native == target:
        raise ValueError("native text in the target language")
    fp = source_fingerprint(conn, sense_id, target, native)
    if fp is None:
        raise ValueError(f"sense {sense_id}: no target content or no {native} equivalent to write from")
    if definition is not None:
        conn.execute("INSERT OR REPLACE INTO definitions(sense_id, lang, text, decided_by) VALUES (?,?,?,?)",
                     (sense_id, native, definition, decided_by))
    if example is not None:
        conn.execute("DELETE FROM examples WHERE sense_id=? AND lang=?", (sense_id, native))
        conn.execute("INSERT INTO examples(sense_id, lang, text, form_used, decided_by) VALUES (?,?,?,?,?)",
                     (sense_id, native, example, form_used or None, decided_by))
    if keep_flag:
        old = conn.execute("SELECT flag, flag_reason FROM native_content WHERE sense_id=? AND lang=?",
                           (sense_id, native)).fetchone()
        if old:
            flag, flag_reason = old[0], old[1]
    conn.execute("INSERT OR REPLACE INTO native_content(sense_id, lang, src_hash, flag, flag_reason, decided_by, "
                 "updated_at) VALUES (?,?,?,?,?,?,?)",
                 (sense_id, native, fp, flag, flag_reason, decided_by, _now()))


# ── free checks ─────────────────────────────────────────────────────────────────────────────────────────────

def is_function_like(term: str, native: str) -> bool:
    """An equivalent that cannot be searched for as a word: a suffix (-e, -ebilmek, …mesin diye), a split or
    alternative form (aussi… que, du / de la / des, lo/la) or only function words (de, à, of)."""
    t = term.strip()
    if not t or t == "—" or _AFFIX.search(t) or "/" in t or "…" in t:
        return True
    toks = checks.tokens(t)
    return not toks or all(x in FUNCTION_WORDS.get(native, set()) for x in toks)


def search_terms(translations: list[str], native: str) -> list[str]:
    """The equivalents that can be looked for in a text, without a bracketed note: "(bir şeyi) atmak" → "atmak"."""
    out = []
    for t in translations:
        t = re.sub(r"\([^)]*\)", " ", t)
        t = " ".join(t.split()).strip(" ,;")
        # dictionary-form particles that a sentence does not repeat: to come → "I came", sich freuen → "ich freue mich"
        t = re.sub(_LEADING.get(native, r"^$"), "", t, flags=re.IGNORECASE).strip()
        # placeholders of a set phrase: to pull someone's leg → "pulling your leg"
        if native == "tr":   # bir şeyi kafaya takmak → kafaya takmak
            t = re.sub(r"(?<!\w)bir şey\w*\s*", "", t)
        t = " ".join(w for w in t.split() if w.lower() not in PLACEHOLDERS.get(native, set()))
        if t and not is_function_like(t, native):
            out.append(t)
    return out


def unverifiable(translations: list[str], native: str) -> bool:
    """No equivalent can be checked in the text (grammar words): the record goes to Claude in any case."""
    return not search_terms(translations[:1], native)


def detect_lang(text: str) -> tuple[str | None, dict[str, int]]:
    toks = checks.tokens(text)
    score = {code: sum(t in words for t in toks) for code, words in STOPWORDS.items()}
    if any(ch in text.lower() for ch in "ğış"):
        score["tr"] += 2
    if any(ch in text.lower() for ch in "äöß"):
        score["de"] += 1
    if any(ch in text.lower() for ch in "ñ¿¡"):
        score["es"] += 2
    best = max(score, key=lambda c: score[c])
    return (best if score[best] else None), score


def check_language(text: str, native: str) -> list[str]:
    best, score = detect_lang(text)
    if best and best != native and score[best] >= 2 and score[best] > score.get(native, 0) + 1:
        return [f"the text looks like {best}, not {native}"]
    return []


def letters_ok(text: str, profile: LanguageProfile, extra: str = "") -> bool:
    """Every letter of a sentence is one of the language's letters (punctuation and digits are fine); `extra`: the
    equivalents, whose own letters are always fine (en éclair, café)."""
    allowed = set(profile.alphabet) | set(profile.extra_letters) | set(profile.lower(extra))
    return all(ch in allowed for ch in profile.lower(text) if ch.isalpha())


def _fold(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.replace("İ", "i").replace("ı", "i").lower())
    return "".join(ch for ch in s if not unicodedata.combining(ch))


def _stem_match(word: str, part: str) -> bool:
    """Inflected form with a changed accent or a short stem: conquis ~ conquérir, intègre ~ intégrer."""
    w, p = _fold(word), _fold(part)
    n = 0
    for a, b in zip(w, p):
        if a != b:
            break
        n += 1
    return n >= max(3, min(len(p) - 2, 5))


def leaks(text: str, lang: str, term: str) -> list[str]:
    """Words of `text` that give the equivalent away (decision 92): a single word, any form or family member of it;
    a multiword equivalent, the phrase itself or every one of its content words (not one word of it: avec, pas,
    uñas, Luft)."""
    if " " not in term.strip():
        return sorted(set(checks.family_words(text, lang, term)))
    if checks.contains_lemma(text, lang, term):
        return [term]
    parts = [x for x in checks.content_parts(term, lang) if x not in FUNCTION_WORDS.get(lang, set())]
    hits = [checks.family_words(text, lang, x) for x in parts]
    return sorted({w for h in hits for w in h}) if parts and all(hits) else []


def _same_text(a: str, b: str) -> bool:
    return bool(a and b) and checks.normalize_basic(a) == checks.normalize_basic(b)


def check_native_definition(text: str, *, native: LanguageProfile, pos: str, translations: list[str],
                            target_lemma: str, target_definition: str = "", max_words: int = 15) -> list[str]:
    """Same limits as the target definition; must not contain the native equivalent (or its word family), since it
    is shown before the translation-bearing native example."""
    t = (text or "").strip()
    if not t:
        return ["native definition is empty"]
    problems = []
    n = checks.word_count(t)
    if n > max_words:
        problems.append(f"definition has {n} words; it must be at most {max_words} words")
    if not letters_ok(t, native, " ".join(translations)):
        problems.append(f"definition contains letters outside the {native.name_en} alphabet")
    for term in search_terms(translations[:1], native.code):   # the primary: the alternatives are fine (decision 92)
        found = leaks(t, native.code, term)
        if found:
            problems.append(f"definition must not contain the primary equivalent '{term}' or a word of its family "
                            f"(found: {', '.join(found)})")
    if checks.contains_lemma(t, native.code, target_lemma) and target_lemma.lower() not in \
            {x.lower() for x in translations}:
        problems.append(f"definition must not contain the target word '{target_lemma}'")
    if _same_text(t, target_definition):
        problems.append("definition is a copy of the target-language definition")
    form = checks.check_definition_form(t, pos=pos, profile=native)
    if form and native.code == "es":   # an infinitive with an enclitic pronoun: darle, ponerlo, quitárselo
        head = checks.tokens(t)[0] if checks.tokens(t) else ""
        bare = _fold(re.sub(r"(?:me|te|se|nos|os)?(?:lo|la|le|los|las|les)?$", "", head))
        if bare != _fold(head) and bare.endswith(("ar", "er", "ir")):
            form = []
    problems += form
    problems += checks.check_spelling(t, lang=native, lemma=translations[0] if translations else "")
    problems += check_language(t, native.code)
    return problems


def example_term(text: str, native: str, translations: list[str], form_used: str | None = None) -> str | None:
    """The equivalent the example uses (primary first), or None."""
    for term in search_terms(translations, native):
        if checks.contains_lemma(text, native, term):
            return term
        # hyphenated words split into tokens (chauve-souris, sous-marine, T-Shirt): the spelling itself, inflected
        if "-" in term and re.search(r"(?<!\w)" + re.escape(term[:max(len(term) - 1, 3)]), text, re.IGNORECASE):
            return term
    fu = (form_used or "").strip()
    # a split form_used ("hat … inne", "wechseln sich ... ab"): every piece is in the sentence
    pieces = [x.strip() for x in re.split(r"\s*(?:\.\.\.|…)\s*", fu) if x.strip()]
    if pieces and not all(re.search(r"(?<!\w)" + re.escape(x) + r"(?!\w)", text, re.IGNORECASE) for x in pieces):
        pieces = fu.split()   # "wechseln sich ab" for "wechseln sich jede Woche ab": each word on its own
    if pieces and all(re.search(r"(?<!\w)" + re.escape(x) + r"(?!\w)", text, re.IGNORECASE) for x in pieces):
        fu_toks = checks.tokens(fu)
        for term in search_terms(translations, native):
            def part_ok(p: str) -> bool:
                if any(w.startswith(p[:max(3, len(p) - 3)]) or _stem_match(w, p) for w in fu_toks):
                    return True
                # German separable verb: "wechseln sich … ab" for abwechseln; with a vowel change, "hielten … inne"
                # for innehalten, "hat … inne" for innehaben (the particle as a word, the verb's first letter)
                return native == "de" and any(
                    p.startswith(y) and len(y) >= 2 and (_stem_match(x, p[len(y):]) or x[:1] == p[len(y):len(y) + 1])
                    for y in fu_toks for x in fu_toks if x != y)
            if all(part_ok(p) for p in checks.tokens(term)):
                return term
    return None


def cloze_spans(text: str, native: str, translations: list[str], form_used: str | None = None) -> list[tuple[int, int]]:
    """Where the equivalent is in the native example (decision 96: the 4th hint is this sentence with it blanked out).
    The analyser's spans of the equivalent first; else the pieces of form_used found as written ("nehre kadar",
    "hat … inne", "conquis")."""
    from wabeely import hints   # noqa: PLC0415 (hints imports checks; no cycle at call time)
    term = example_term(text, native, translations, form_used)
    if term:
        sp = hints.word_spans(text, native, term, form_used)
        # form_used as one phrase in the sentence wins where it overlaps the analyser: "en quelque sorte" whole, not
        # "en" + "sorte"; "kale çizgisinde" without "Kaleci" (v4 pilot)
        fu = (form_used or "").strip()
        m = re.search(r"(?<!\w)" + re.escape(fu) + r"(?!\w)", text, re.IGNORECASE) if fu and "…" not in fu and "..." not in fu else None
        if m and sp and any(a < m.end() and m.start() < b for a, b in sp):
            return [(m.start(), m.end())]
        if sp:
            return sp
        if "-" in term:   # chauve-souris, sous-marine: the hyphenated word as written, with its ending
            m = re.search(r"(?<!\w)" + re.escape(term[:max(len(term) - 1, 3)]) + r"[\w-]*", text, re.IGNORECASE)
            if m:
                return [(m.start(), m.end())]
    fu = (form_used or "").strip()
    pieces = [x.strip() for x in re.split(r"\s*(?:\.\.\.|…)\s*", fu) if x.strip()]
    if not all(re.search(r"(?<!\w)" + re.escape(x) + r"(?!\w)", text, re.IGNORECASE) for x in pieces):
        pieces = fu.split()   # "wechseln sich ab" for "wechseln sich jede Woche ab"
    spans = []
    for x in pieces:
        m = re.search(r"(?<!\w)" + re.escape(x) + r"(?!\w)", text, re.IGNORECASE)
        if not m:
            return []
        spans.append((m.start(), m.end()))
    return sorted(spans)


def cloze_text(text: str, native: str, translations: list[str], form_used: str | None = None) -> str | None:
    from wabeely import hints   # noqa: PLC0415
    sp = cloze_spans(text, native, translations, form_used)
    if not sp:
        return None
    out, last = [], 0
    for a, b in sp:
        out.append(text[last:a])
        out.append(hints.BLANK)
        last = b
    return "".join(out + [text[last:]])


def check_native_example(text: str, *, native: LanguageProfile, translations: list[str], target_example: str = "",
                         form_used: str | None = None, length: tuple[int, int] = (5, 12)) -> list[str]:
    t = (text or "").strip()
    if not t:
        return ["native example is empty"]
    problems = []
    lo, hi = length
    n = checks.word_count(t)
    if not (lo <= n <= hi):
        problems.append(f"example has {n} words; it must have {lo}-{hi} words")
    if not letters_ok(t, native, " ".join(translations)):
        problems.append(f"example contains letters outside the {native.name_en} alphabet")
    if not unverifiable(translations, native.code) and example_term(t, native.code, translations, form_used) is None:
        problems.append("example must contain the primary equivalent '" + translations[0] + "' (or one of the "
                        "alternatives: " + ", ".join(translations[1:] or ["none"]) + "); an inflected form is fine")
    elif (form_used or not unverifiable(translations, native.code)) and \
            cloze_text(t, native.code, translations, form_used) is None:
        problems.append("the equivalent cannot be blanked out in the example; form_used must be written exactly as "
                        "in the sentence")
    if _same_text(t, target_example):
        problems.append("example is a copy of the target-language example")
    problems += checks.check_spelling(t, lang=native, lemma=translations[0] if translations else "")
    problems += check_language(t, native.code)
    return problems


def tidy(text: str, native: str) -> str:
    """Dictionary style like the target definitions: no final period; lower-case start except German (nouns)."""
    t = " ".join((text or "").split()).strip()
    while t.endswith(".") and not t.endswith(".."):
        t = t[:-1].rstrip()
    if native != "de" and t[:1].isupper() and not t.startswith("I "):
        t = t[0].lower() + t[1:]
    return t
