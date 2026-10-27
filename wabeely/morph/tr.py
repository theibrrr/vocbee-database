"""Turkish: is a token a form of a lemma? (deterministic checks only)

Turkish is agglutinative, so the forms of a word cannot be listed; `is_form` asks the Zemberek analyser
(zeyrek, MIT; lexicon Apache 2.0) whether the token's lemma is the given lemma (yüzümü → yüz, gidiyor → gitmek,
kitabı → kitap, ağzı → ağız). Without zeyrek, or for words it does not know, a rule fallback is used:
lemma / verb stem + suffix, with consonant softening (kitap → kitab-, renk → reng-, git → gid-) and the
dropped vowel of ağız → ağz-."""

from __future__ import annotations

import logging
import threading
from functools import lru_cache

SOFT = {"p": "b", "ç": "c", "t": "d", "k": "ğ"}
VOWELS = set("aeıioöuü")


def lower(s: str) -> str:
    return s.replace("I", "ı").replace("İ", "i").lower()


@lru_cache(maxsize=1)
def _analyzer():
    try:
        logging.disable(logging.CRITICAL)  # zeyrek logs every analysis
        import zeyrek  # noqa: PLC0415
        return zeyrek.MorphAnalyzer()
    except Exception:  # noqa: BLE001
        return None
    finally:
        logging.disable(logging.NOTSET)


_LOCK = threading.Lock()   # zeyrek is not thread-safe; the pipeline checks content from many threads


class _ParseError(Exception):
    pass


@lru_cache(maxsize=200_000)
def _lemmas_cached(token: str) -> frozenset[str]:
    a = _analyzer()
    if a is None:
        return frozenset()
    with _LOCK:
        prev = logging.root.manager.disable
        logging.disable(logging.CRITICAL)
        try:
            return frozenset(lower(x.dict_item.lemma) for x in a._parse(token))  # noqa: SLF001
        except Exception as e:  # noqa: BLE001
            raise _ParseError from e   # not cached: a failed parse must not stick as "unknown word"
        finally:
            logging.disable(prev)


def lemmas_of(token: str) -> frozenset[str]:
    try:
        return _lemmas_cached(lower(token))
    except _ParseError:
        return frozenset()


def stems(lemma: str, pos: str | None = None) -> set[str]:
    """Written stems a suffixed form can start with."""
    w = lower(lemma)
    out = {w}
    if w.endswith(("mak", "mek")) and pos in (None, "verb", "unknown") and len(w) > 4:
        v = w[:-3]
        out.add(v)
        if v[-1] in SOFT and len(v) <= 3:          # git → gid-iyor, et → ed-iyor (one-syllable stems)
            out.add(v[:-1] + SOFT[v[-1]])
    else:
        if w[-1] in SOFT and len(w) >= 3:          # kitap → kitab-ı, renk → reng-i
            out.add(w[:-1] + SOFT[w[-1]])
            if w.endswith("nk"):
                out.add(w[:-1] + "g")
        if len(w) >= 4 and w[-1] not in VOWELS and w[-2] in "ıiuü" and w[-3] not in VOWELS:
            out.add(w[:-2] + w[-1])                # ağız → ağz-ı, burun → burn-u
    return out


def is_form(token: str, lemma: str, pos: str | None = None) -> bool:
    t, w = lower(token), lower(lemma)
    if t == w:
        return True
    found = lemmas_of(t)
    fallback = any(t.startswith(s) and len(t) - len(s) <= 8 for s in stems(w, pos) if len(s) >= 2)
    if found:
        if w in found:
            return True
        # zeyrek reduces a derived verb to its root (adlandırdı → ad, adlanmak; never adlandırmak): accept when
        # the token is the lemma's stem + suffixes and every analysis root is a prefix of the lemma's stem
        # (gözlük for göz stays rejected: its root gözlük is not a prefix of göz)
        own = stems(w, pos)
        return fallback and all(any(o.startswith(r) for o in own for r in stems(f)) for f in found)
    # fallback (zeyrek missing or the word is unknown to it)
    return fallback


def forms(lemma: str, pos: str | None = None) -> set[str]:
    """Finite set for callers that need one (the lemma and its stems); prefer is_form."""
    return stems(lemma, pos)
