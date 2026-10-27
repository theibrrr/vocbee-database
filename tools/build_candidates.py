"""Ticari kullanıma uygun kaynaklardan hedef dil başına A1–C1 aday kelime listesi (Görev 1). API yok.

Girdiler (hepsi ticari kullanıma uygun, share-alike yok):
  * data/derived/bridge/<dil>_from_en.tsv     kavram köprüsü (kendi verimiz; seviye CEFR-J'den miras)
  * data/derived/freq/<dil>_tatoeba.tsv        Tatoeba sıklığı (CC BY 2.0 FR)
  * data/derived/freq/<dil>_commonvoice.tsv    Common Voice sıklığı (CC0)          — varsa
  * data/derived/freq/<dil>_ngram.tsv          Google Books Ngram (CC BY 3.0)      — varsa
  * data/derived/wikidata/<dil>_lexemes.tsv    Wikidata Lexemes (CC0): lemma doğrulama, tür, cinsiyet — varsa
  * data/derived/wikidata/<dil>_forms.tsv      Wikidata çekimli biçimler (CC0)     — varsa
  * EN için: data/raw/cefrj + dist/content.db (A1–B2 hazır; sadece C1 adayı çıkarılır)

    python tools/build_candidates.py de es fr tr en [--c1 1500]
    → data/derived/candidates/<dil>.tsv + ekrana seviye sayıları ve örnekler

Seviye (anchor): köprü seviyesi B (EN anlamların en düşüğü) ile sıklık kovası F birlikte:
anchor = B, ama F'den en fazla bir seviye uzak (clamp(B, F-1, F+1)); köprüde yoksa F.
Sıklık kovaları EN A1–B2 kelime dağılımına göre (content.db: 970 / 1.408 / 2.116 / 2.188) + C1 kotası.
Bu seviye son karar değil: anlam aşamasında iki modelin oyu karar verir (çapa olarak verilir).
"""
from __future__ import annotations

import argparse
import bz2
import csv
import math
import re
import sqlite3
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DER = ROOT / "data" / "derived"
LEVELS = ["A1", "A2", "B1", "B2", "C1"]
EN_WORDS_PER_LEVEL = [970, 1408, 2116, 2188]  # content.db 1.1.0-en-tr, words by lowest sense level
CORPUS_WEIGHTS = {"tatoeba": 0.5, "commonvoice": 0.25, "ngram": 0.25}
CLOSED_POS = {"preposition", "pronoun", "determiner", "conjunction", "article", "particle", "postposition"}


def lower(s: str, lang: str) -> str:
    if lang == "tr":
        s = s.replace("I", "ı").replace("İ", "i")
    return s.lower()


try:
    import simplemma  # type: ignore
except ImportError:  # pragma: no cover
    simplemma = None


def lemmatize(w: str, lang: str) -> str:
    if simplemma is None:
        return ""  # unknown: never confirms an inflection
    try:
        return simplemma.lemmatize(w, lang=lang)
    except Exception:  # noqa: BLE001
        return w


def read_tsv(path: Path):
    with open(path, encoding="utf-8") as f:
        rows = (line for line in f if not line.startswith("#"))
        yield from csv.DictReader(rows, delimiter="\t", quoting=csv.QUOTE_NONE)


def load_freq(lang: str):
    """Combined frequency: weighted geometric mean of per-million counts over the available corpora."""
    per, caps, used = {}, defaultdict(list), []
    for corpus in CORPUS_WEIGHTS:
        p = DER / "freq" / f"{lang}_{corpus}.tsv"
        if not p.exists():
            continue
        rows = list(read_tsv(p))
        total = sum(int(r["count"]) for r in rows) or 1
        d = {}
        for r in rows:
            k = r["lemma"]
            d[k] = d.get(k, 0) + int(r["count"]) * 1e6 / total
            if r.get("cap") not in (None, ""):
                caps[k].append(float(r["cap"]))
        per[corpus] = (d, min(d.values()) / 2)
        used.append(corpus)
    keys = set().union(*(d for d, _ in per.values())) if per else set()
    wsum = sum(CORPUS_WEIGHTS[c] for c in used) or 1
    score = {}
    for k in keys:
        s = sum(CORPUS_WEIGHTS[c] * math.log(per[c][0].get(k, per[c][1])) for c in used)
        score[k] = math.exp(s / wsum)
    present = {k: sum(k in per[c][0] for c in used) for k in keys}
    cap = {k: sum(v) / len(v) for k, v in caps.items()}
    return score, present, cap, used


# Lexicons good enough to REJECT a word that is missing from them (Wikidata fr ≈31k lexemes, tr ≈2k: not strict;
# Turkish uses the Zemberek lexicon instead). In non-strict languages a lexicon hit is positive evidence only.
STRICT_LEXICON = {"de", "es", "en", "tr"}


def load_lexemes(lang: str):
    lex, forms = defaultdict(set), defaultdict(set)
    gender: dict[str, Counter] = defaultdict(Counter)  # lemma → gender → weight (forms + 1 per lexeme)
    files = [DER / "wikidata" / f"{lang}_lexemes.tsv", DER / "lexicon" / f"{lang}_zemberek.tsv"]
    for p in files:
        if p.exists():
            for r in read_tsv(p):
                lex[r["lemma"]].add(r["pos"])
                if r["gender"] and r["pos"] == "noun":  # adjectives/numerals carry no article (verde, cuatro)
                    for g in r["gender"].split(","):
                        gender[r["lemma"]][g] += int(r["n_forms"] or 0) + 1
    fp = DER / "wikidata" / f"{lang}_forms.tsv"
    if fp.exists():
        for r in read_tsv(fp):
            forms[r["form"]].add((r["lemma"], r["pos"]))
    strict = lang in STRICT_LEXICON and any(p.exists() for p in files)
    return lex, forms, gender, strict


def load_corpus_grammar(lang: str):
    """Article counts (tools/corpus_grammar.py) and Spanish reflexive-use counts."""
    gen, refl = {}, {}
    p = DER / "grammar" / f"{lang}_gender.tsv"
    if p.exists():
        for r in read_tsv(p):
            m, f, el = int(r["m"]), int(r["f"]), int(r.get("el") or 0)
            gen[r["lemma"]] = (m + (el if f <= 0.1 * (m + el) else 0), f)  # el hermano → m ; el agua + esta agua → f
    p = DER / "grammar" / f"{lang}_reflexive.tsv"
    if p.exists():
        refl = {r["lemma"]: (int(r["reflexive"]), int(r["total"])) for r in read_tsv(p)}
    return gen, refl


def decide_gender(w: str, wd_weights: Counter, ev: tuple[int, int] | None) -> tuple[str, str]:
    """Wikidata gender checked against article counts. Returns (gender, flag).
    Several noun lexemes (der Tag / das Tag): the one with far more forms wins; else ambiguous (das/der/die Band)."""
    wd: set[str] = set()
    if wd_weights:
        top = wd_weights.most_common()
        wd = {top[0][0]} if len(top) == 1 or top[0][1] >= 2 * top[1][1] else {g for g, _ in top}
    cg = ""
    if ev and (sum(ev) >= 5 or (sum(ev) >= 3 and 0 in ev)):  # ≥85 % of ≥5 articles, or 3+ unanimous
        m, f = ev
        cg = "m" if m / (m + f) >= 0.85 else "f" if f / (m + f) >= 0.85 else ""
    if cg:
        if not wd:
            return cg, "gender_corpus"
        if cg in wd:
            return cg, ""
        return cg, "gender_fixed"  # Wikidata disagrees with the articles (razón m → f)
    if len(wd) == 1:
        return next(iter(wd)), ""
    if wd:
        return ",".join(sorted(wd)), "gender_ambiguous"  # die/der Mode: the sense stage decides
    return "", ""


# Frequency-only words that are not learner vocabulary (letter names, sound words). Bridge words are not affected.
CANDIDATE_BLOCKLIST = {
    "es": {"be", "ce", "efe", "ge", "hache", "jota", "ka", "elle", "eme", "ene", "eñe", "pe", "cu", "erre", "uve",
           "equis", "rá"},
    "fr": {"del", "çà", "aujourd", "jusqu", "lorsqu", "puisqu", "quelqu", "qu", "hui", "er"},  # apostrophe fragments
    "tr": {"bip", "he", "sikmek"},
    "de": set(), "en": {"re"},
}
TR_VERB_ENDINGS = ("mek", "mak", "di", "dı", "du", "dü", "ti", "tı", "tu", "tü", "iyor", "ıyor", "uyor", "üyor", "yor",
                   "ecek", "acak", "miş", "mış", "muş", "müş", "meli", "malı", "me", "ma")
TR_LIGHT_VERBS = {"etmek", "olmak", "yapmak", "vermek", "almak", "çekmek", "kılmak", "eylemek", "tutmak", "düşmek",
                  "açmak", "kurmak", "atmak", "çalmak", "basmak", "kesmek", "koymak", "bulmak", "görmek"}
FR_ELISION = re.compile(r"\b(aujourd|jusqu|lorsqu|puisqu|quelqu|qu|d|l|j|s|n|m|t|c) (?=[aeiouyhéèêëàâîïôûœ])")


L3 = {"de": "deu", "es": "spa", "fr": "fra", "tr": "tur", "en": "eng"}
PHRASE_WORD = re.compile(r"[^\W\d_]+", re.UNICODE)


def attest_phrases(lang: str, phrases: list[str]) -> Counter:
    """How often each multiword candidate occurs in Tatoeba, compared lemma by lemma
    (yardım etmek ~ "yardım etti", faire la cuisine ~ "fait la cuisine")."""
    def lem_seq(text: str) -> list[str]:
        if lang == "tr":
            text = re.sub(r"[’'][^\W\d_]+", "", text)
        toks = PHRASE_WORD.findall(text.replace("'", " ").replace("’", " "))
        return [lower(lemmatize(t, lang) or t, lang) for t in toks]

    index: dict[str, list[tuple[str, tuple[str, ...]]]] = defaultdict(list)
    for ph in phrases:
        seq = tuple(lem_seq(ph))
        if len(seq) >= 2:
            index[seq[0]].append((ph, seq))
    hits: Counter = Counter()
    src = ROOT / "data" / "raw" / "tatoeba" / L3[lang] / f"{L3[lang]}_sentences.tsv.bz2"
    if not index or not src.exists():
        return hits
    cache: dict[str, str] = {}
    with bz2.open(src, "rt", encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 3:
                continue
            toks = PHRASE_WORD.findall(parts[2].replace("'", " ").replace("’", " ") if lang != "tr"
                                       else re.sub(r"[’'][^\W\d_]+", "", parts[2]))
            seq = []
            for t in toks:
                v = cache.get(t)
                if v is None:
                    v = cache[t] = lower(lemmatize(t, lang) or t, lang)
                seq.append(v)
            for i, x in enumerate(seq):
                for ph, ps in index.get(x, ()):
                    if tuple(seq[i:i + len(ps)]) == ps:
                        hits[ph] += 1
    return hits


def tr_corpus_stats(words: set[str], pairs: set[tuple[str, str]]) -> tuple[dict, Counter]:
    """One pass over Tatoeba tur (TR pilot 1):
    * light-verb use: word -> [occurrences, followed by et-/ed-, followed by ol- (not "olarak")];
    * bigram counts for the given (a, b) pairs (birgün vs "bir gün")."""
    src = ROOT / "data" / "raw" / "tatoeba" / "tur" / "tur_sentences.tsv.bz2"
    out: dict[str, list[int]] = {w: [0, 0, 0] for w in words}
    bigrams: Counter = Counter()
    if not src.exists():
        return {}, bigrams
    with bz2.open(src, "rt", encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 3:
                continue
            toks = [lower(t, "tr") for t in PHRASE_WORD.findall(re.sub(r"[’'][^\W\d_]+", "", parts[2]))]
            for i, t in enumerate(toks):
                nxt = toks[i + 1] if i + 1 < len(toks) else ""
                if pairs and (t, nxt) in pairs:
                    bigrams[(t, nxt)] += 1
                c = out.get(t)
                if c is None:
                    continue
                c[0] += 1
                if nxt.startswith(("et", "ed")):
                    c[1] += 1
                elif nxt.startswith("ol") and not nxt.startswith("olarak"):   # "doktor olarak" = as a doctor
                    c[2] += 1
    use = {w: (n, e + o, "etmek" if e >= o else "olmak") for w, (n, e, o) in out.items() if n}
    return use, bigrams


def tr_light_verb_compounds(rows: list[dict], lexicon: set[str]) -> list[dict]:
    """Two Turkish fixes from TR pilot 1, both for frequency-only words (bridge words are words of their own):
    * a wrong join (birgün, birşey): both halves are dictionary words, Tatoeba writes them apart >= 5x more often
      and the spaced form is already a candidate → the joined one is dropped;
    * a word that occurs >= 90 % before etmek/olmak (>= 5 times) becomes the compound verb
      (empoze → empoze etmek), keeping its level. yardım / kabul (bridge) stay nouns."""
    cands = {r["lemma"] for r in rows if r["tier"] == "core" and r["sources"] == "freq" and " " not in r["lemma"]}
    splits = {w: (w[:i], w[i:]) for w in cands for i in range(2, len(w) - 1)
              if w[:i] in lexicon and w[i:] in lexicon}
    use, bigrams = tr_corpus_stats(cands, set(splits.values()))
    by_lemma = {r["lemma"]: r for r in rows}
    out = []
    for r in rows:
        w = r["lemma"]
        if w in splits:
            a, b = splits[w]
            n_join = (use.get(w) or (0,))[0]
            spaced = f"{a} {b}"
            # only when the spaced form is already a candidate: many joins are correct (birtakım, binyıl)
            if bigrams[(a, b)] >= max(5, 5 * n_join) and spaced in by_lemma and by_lemma[spaced]["tier"] == "core":
                out.append({**r, "tier": "", "keep": 0, "flags": ",".join(x for x in [r["flags"], "wrong_join"] if x)})
                continue
        u = use.get(r["lemma"])
        if r["lemma"] in cands and u and u[0] >= 5 and u[1] / u[0] >= 0.9:
            new = f"{r['lemma']} {u[2]}"
            old = by_lemma.get(new)
            if old is not None:           # the compound was already a (tail) bridge candidate: replace it
                old["tier"], old["keep"] = "", 0
                old["flags"] = ",".join(x for x in [old["flags"], "merged_light_verb"] if x)
            r = {**r, "lemma": new, "play_len": 0, "pos": "verb",
                 "flags": ",".join(x for x in [r["flags"], "multiword", "light_verb_compound"] if x)}
        out.append(r)
    return out


def play_len(lemma: str, lang: str, pos: set[str]) -> int:
    w = lemma
    if lang == "tr" and w.endswith(("mak", "mek")) and ("verb" in pos or not pos):
        w = w[:-3]
    if lang == "de":
        w = w.replace("ß", "ss")
    if lang == "fr":
        w = w.replace("œ", "oe").replace("æ", "ae")
    w = "".join(c for c in unicodedata.normalize("NFC", w) if c.isalpha())
    return len(w)


def base_verb(lemma: str, lang: str) -> str | None:
    """Reflexive bridge entries → base verb (mudarse → mudar, se fissurer → fissurer, sich verbeugen → verbeugen).
    The sense stage decides whether the reflexive use is its own sense."""
    w = lemma.replace("_", " ").strip()
    if lang == "es" and " " not in w and w.endswith(("arse", "erse", "irse")) and len(w) > 4:  # darse → dar
        return w[:-2]
    if lang == "fr":
        for p in ("se ", "s'", "s’"):
            if w.startswith(p) and " " not in w[len(p):]:
                return w[len(p):]
    if lang == "de":
        for p in ("sich ",):
            if w.startswith(p) and " " not in w[len(p):]:
                return w[len(p):]
        if w.startswith("sich") and " " not in w and len(w) > 7:
            return w[4:]  # "sichverbeugen" (fingerprint without space)
    return None


def freq_key(lemma: str, lang: str) -> str:
    """Bridge lemma → key used in the frequency lists (simplemma lemmas)."""
    if lang == "tr" and " " not in lemma and lemma.endswith(("mak", "mek")) and len(lemma) > 4:
        return lemma[:-3]  # simplemma tr gives verb stems: gelmek → gel
    return lemma


def level_of_rank(rank: int | None, cuts: list[int]) -> int | None:
    if rank is None:
        return None
    for i, c in enumerate(cuts):
        if rank <= c:
            return i
    return len(cuts)  # beyond C1 quota


def en_published() -> set[str]:
    """English words that have ever been exported (data/id_registry.tsv, kind word, key en:<lemma>)."""
    reg = ROOT / "data" / "id_registry.tsv"
    out = set()
    if reg.exists():
        for line in reg.read_text(encoding="utf-8").splitlines()[1:]:
            kind, key, _ = (line.split("	") + ["", "", ""])[:3]
            if kind == "word" and key.startswith("en:"):
                out.add(key[3:].lower())
    return out


def en_existing() -> set[str]:
    """CEFR-J headwords + every English word already published (1.x). C1 candidates come after these.
    (pipeline_v2.db words are NOT excluded: its unpublished C1 words came from Openjam, which this list replaces.)"""
    out = set(en_published())
    cj = ROOT / "data" / "raw" / "cefrj" / "cefrj-vocabulary-profile-1.5.csv"
    with open(cj, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            for v in r["headword"].split("/"):
                out.add(v.strip().lower())
    return out


def en_published_rows(rank: dict[str, int], lex) -> list[dict]:
    """English words of content.db 1.x that only Openjam had brought in (134; 129 frozen puzzles use them).
    They stay when a licensed frequency source attests them (Tatoeba / Common Voice / Ngram rank), so the
    published sense and puzzle ids keep working; otherwise they are dropped (halloween, promising)."""
    cj = ROOT / "data" / "raw" / "cefrj" / "cefrj-vocabulary-profile-1.5.csv"
    cefrj = set()
    with open(cj, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            cefrj |= {v.strip().lower() for v in r["headword"].split("/")}
    out = []
    for w in sorted(en_published() - cefrj):
        r = rank.get(w) or rank.get(w.capitalize())
        out.append({"lemma": w, "anchor_cefr": "C1", "bridge_cefr": "", "freq_cefr": "C1+", "freq_rank": r or "",
                    "pos": ",".join(sorted(lex.get(w, set()) - {"verb_stem"})), "gender": "", "play_len": len(w),
                    "sources": "published,freq", "flags": "" if r else "no_freq,published_unattested",
                    "keep": int(bool(r)), "tier": "core" if r else "", "en_senses": ""})
    return out


def build(lang: str, c1_quota: int) -> dict:
    score, present, cap, used = load_freq(lang)
    lex, forms, gender, have_lex = load_lexemes(lang)
    art_gender, reflexive = load_corpus_grammar(lang)
    # lowercase index for case restoration (German nouns: fingerprint words are often lowercased)
    by_lower = defaultdict(list)
    for k in set(score) | set(lex):
        by_lower[lower(k, lang)].append(k)

    def resolve(w: str) -> str:
        if lang == "de" and w[:1].islower() and " " not in w:
            cap_w = w[:1].upper() + w[1:]
            if "noun" in lex.get(cap_w, ()) and (not (lex.get(w, set()) - {"proper_noun"})
                                                 or score.get(cap_w, 0) > 3 * score.get(w, 0)):
                return cap_w  # fingerprint wrote the noun lowercase; the adjective "rauch" is archaic
        if w in score or w in lex:
            return w
        alts = by_lower.get(lower(w, lang), [])
        if alts:
            return max(alts, key=lambda a: (("noun" in lex.get(a, ())), score.get(a, 0)))
        return w

    def pronominal(w: str) -> str:
        """Spanish verbs used (almost) only reflexively keep -se as the dictionary form: jactar → jactarse."""
        if lang != "es" or " " in w or not w.endswith(("ar", "er", "ir")):
            return w
        rf, tot = reflexive.get(w, (0, 0))
        return w + "se" if tot >= 10 and rf / tot >= 0.88 else w  # desconocer 0,876 ("se desconoce") stays

    # ---- candidates from the bridge
    cand: dict[str, dict] = {}
    bridge_path = DER / "bridge" / f"{lang}_from_en.tsv"
    if lang != "en":
        for r in read_tsv(bridge_path):
            b = r["min_cefr"]
            if b not in LEVELS[:4]:  # C1 in the bridge came from Openjam (not licensed): no level inherited
                b = None
            raw = r["lemma"].replace("_", " ").strip()  # fingerprints sometimes use snake_case (faire_un_pas)
            raw = " ".join(raw.split())
            if lang == "fr" and " " in raw:
                raw = FR_ELISION.sub(r"\1'", raw)  # être d accord → être d'accord
            w = resolve(base_verb(raw, lang) or raw)
            if " " in w:
                hy = resolve(w.replace(" ", "-"))
                if hy in lex or hy in score:            # "e mail" (hyphen lost in a fingerprint) → E-Mail
                    w = hy
            if lang == "de" and " " in w:   # pilot DE: "heute abend" → "heute Abend", "in den Ruhestand gehen"
                def de_case(part: str) -> str:
                    r = resolve(part) if len(part) >= 3 else part
                    cap = part[:1].upper() + part[1:]
                    if r == part and part.islower() and part not in lex and (score.get(cap, 0) > 3 * score.get(part, 0)
                                                         or "noun" in lex.get(lemmatize(cap, "de"), ())):
                        r = cap                         # "im grunde" → "im Grunde" (inflected form of the noun Grund)
                    return r
                w = " ".join(de_case(part) for part in w.split())
            w = pronominal(w)
            e = cand.setdefault(w, {"lemma": w, "bridge": None, "en": r["en_senses"], "src": set()})
            if b and (e["bridge"] is None or LEVELS.index(b) < LEVELS.index(e["bridge"])):
                e["bridge"] = b
            e["src"].add("bridge")

    # ---- frequency ranking over plausible single-word lemmas
    def plausible(k: str) -> bool:
        if not k or any(ch.isdigit() for ch in k) or "." in k:
            return False
        if len(k) > 1 and k.isupper():
            return False  # abbreviation
        if lang != "de" and cap.get(k, 0) >= 0.6:
            return False  # proper noun (capitalized inside sentences)
        pos = lex.get(k)
        if have_lex and not pos:
            return False
        if pos and pos <= {"proper_noun", "abbreviation", "initialism", "acronym", "suffix", "prefix", "affix",
                           "contraction"}:
            return False
        if k in CANDIDATE_BLOCKLIST.get(lang, ()):
            return False
        if len(k) <= 2 and not ((pos or set()) & (CLOSED_POS | {"conjunction", "preposition", "adverb", "interjection"})):
            return False  # en "t", "re" (don't, you're), de "o"
        if not pos and "-" in k:
            return False  # fr "voulez-vous", en "t" (don't), unless a lexicon knows it
        return True

    stem_inf: dict[str, str] = {}
    if lang == "tr":
        # simplemma gives Turkish verb stems (gel); the dictionary form is the infinitive (gelmek).
        # Only when the stem is not a word of its own (bile "even" is not bilemek; kan "blood" is not kanmak).
        # A stem that is also a noun/adjective (diril, ardıl) maps only if the corpus shows verb endings on it.
        top_forms: dict[str, list[str]] = defaultdict(list)
        for corpus in ("tatoeba", "commonvoice"):
            fpath = DER / "freq" / f"tr_{corpus}.tsv"
            if fpath.exists():
                for r in read_tsv(fpath):
                    top_forms[r["lemma"]] += r["top_forms"].split(",")

        def verbal(stem: str) -> bool:
            return any(f.startswith(stem) and f[len(stem):].startswith(TR_VERB_ENDINGS) for f in top_forms.get(stem, ()))

        for k, pos in lex.items():
            if "verb" in pos and k.endswith(("mak", "mek")) and " " not in k:
                stem = k[:-3]
                if stem in score and stem not in cand and (not (lex.get(stem, set()) - {"verb_stem"}) or verbal(stem)):
                    stem_inf.setdefault(stem, k)  # kan, yaz, bile come from the bridge as real words
        for stem in stem_inf:
            lex.setdefault(stem, set()).add("verb_stem")

    ranked = [k for k in sorted(score, key=score.get, reverse=True) if plausible(k)]
    rank = {k: i + 1 for i, k in enumerate(ranked)}
    for stem, inf in stem_inf.items():  # infinitive shares its stem's rank
        if stem in rank:
            rank.setdefault(inf, rank[stem])
    cuts, acc = [], 0
    for n in EN_WORDS_PER_LEVEL:
        acc += n
        cuts.append(acc)

    c1_band = cuts[-1] + c1_quota  # ranks inside the C1 band; beyond = rare in every licensed corpus
    tr_morph = None
    if lang == "tr":
        try:
            import logging  # noqa: PLC0415
            import zeyrek  # noqa: PLC0415
            logging.disable(logging.CRITICAL)  # zeyrek logs every analysis
            tr_morph = zeyrek.MorphAnalyzer()
        except Exception:  # noqa: BLE001
            tr_morph = None

    def tr_known(w: str) -> bool:
        """Derived Turkish words (koşucu, gizlenmek) are not lexicon roots; Zemberek's analyzer still knows them."""
        if tr_morph is None:
            return False
        try:
            return any(a for a in tr_morph._parse(w))  # noqa: SLF001 — single-word parse, no nltk tokenizer
        except Exception:  # noqa: BLE001
            return False

    def tr_compositional(w: str) -> bool:
        """Turkish phrases a learner can build from words already in the list. Kept (lexical units):
        light-verb compounds (yardım etmek, şarkı söylemek is not light → compositional only if both parts are
        candidates and the first is a case-marked noun) and phrases with a closed-class word (o yüzden, her biri)."""
        parts = w.split()
        if any(lex.get(p, set()) & (CLOSED_POS | {"conjunction", "postposition", "determiner", "pronoun"}) for p in parts):
            return False  # o yüzden, çoğu zaman, her biri
        last, first = parts[-1], parts[0]
        if last in TR_LIGHT_VERBS:
            return False  # yardım etmek, telefon açmak
        stem_last = last[:-3] if last.endswith(("mak", "mek")) else None
        if stem_last is not None:
            # fırında pişirmek, gidip almak: case-marked / converb first word + an ordinary verb
            return first not in cand and len(parts) == 2 and last in cand
        # izafet compound: kamp yeri, saç kesimi, ısıtma sistemi (2nd word carries the possessive suffix)
        if len(parts) == 2 and last[-1:] in "ıiuü":
            return any(last[:-k] in cand or last[:-k] in lex for k in (1, 2) if len(last) - k >= 2)
        return False

    def make_row(w: str, e: dict, c1: bool = False) -> dict:
        base = w[:-2] if lang == "es" and w.endswith("se") and w[:-2] in rank else None  # mudarse → mudar
        fk = w if w in rank else base or freq_key(w, lang)
        pos = lex.get(w) or (lex.get(base, set()) if base else set())
        flags = []
        multi = " " in w
        if multi:
            flags.append("multiword")
        if have_lex and not multi and not pos:
            if lang == "tr" and tr_known(w):
                flags.append("derived")
            else:
                flags.append("not_in_lexemes")
        if pos and pos <= {"proper_noun"}:
            flags.append("proper_noun")
        elif lang != "de" and cap.get(fk, 0) >= 0.6:
            flags.append("capitalized")
        if not multi and w in forms and not (pos - {"proper_noun"}) and lemmatize(w, lang) != w:
            flags.append("inflected_form")  # known only as a form of another lemma, and the lemmatizer agrees
        if not multi and (len(w) > 1 and w.isupper() or "." in w or any(ch.isdigit() for ch in w)):
            flags.append("abbrev_or_digit")
        if not multi and w.startswith("-"):
            flags.append("suffix")
        freq_only = "bridge" not in e["src"]
        if (freq_only and not multi and lang != "tr" and "inflected_form" not in flags
                and not (pos - {"proper_noun", "verb_stem"})):
            lw = lemmatize(w, lang)
            verb_form_used_as_noun = (w in forms and all(fp == "verb" for _, fp in forms[w])
                                      and sum(art_gender.get(w, (0, 0))) >= 10)  # la télécommande, la donne
            if (w in forms and not verb_form_used_as_noun) or (lw and lower(lw, lang) != lower(w, lang)):
                flags.append("inflected_form")  # fr consulte → consulter, guette → guetter (Wikidata forms)
        if w in CANDIDATE_BLOCKLIST.get(lang, ()):
            flags.append("blocklist")
        if freq_only and lang == "de" and "proper_noun" in pos:
            flags.append("proper_noun")  # Johannes: German capitalization cannot tell names from nouns
        if multi and lang == "tr" and tr_compositional(w) and phrase_hits.get(w, 0) < 20:  # doğum günü stays
            flags.append("compositional")  # kamp yeri, ısıtma sistemi, fırında pişirmek
        if freq_only and pos and pos <= {"interjection"} and len(w) <= 4:
            flags.append("interjection")  # bip, ah: sound words, not vocabulary
        if lang in ("de", "es", "fr") and not multi:
            ev = art_gender.get(w)
            if "noun" in pos and pos & {"verb", "numeral", "adjective"}:
                # el querer, el cuatro, el verde: the word also has a non-noun reading; the sense stage gives
                # grammar.gender per noun sense (checked against Wikidata + article counts)
                g, gflag = "", ""
            elif "noun" in pos or (not pos and ev and sum(ev) >= 10):
                # articles before a verb are object pronouns (la quiero): no corpus evidence for verbs
                g, gflag = decide_gender(w, gender.get(w, Counter()), ev)
            else:
                g, gflag = "", ""
            if gflag:
                flags.append(gflag)
        else:
            g = ""
        unattested = multi and phrase_hits.get(w, 0) < 3
        r = rank.get(fk)
        nofreq = fk not in score
        if nofreq and not multi:
            flags.append("no_freq")
        f = level_of_rank(r, cuts)  # 0..3 = A1..B2, 4 = beyond B2
        b = LEVELS.index(e["bridge"]) if e["bridge"] else None
        if c1:
            a = 4
        elif b is not None:
            # bridge level, moved at most one step by frequency; the bridge never yields C1 (no licensed EN C1)
            a = b if f is None else min(max(min(b, f + 1), f - 1), 3)
        else:
            a = f if f is not None and f <= 3 else None
        weak = (not multi) and nofreq and "not_in_lexemes" in flags  # odd bridge translation no source attests
        # tail: bridge B1/B2 words that are rare or absent in every licensed corpus (rare synonyms, long compounds).
        # Kept in the file for later recovery, not counted in the core list.
        tail = (not c1) and b is not None and b >= 2 and (r is None or r > c1_band)
        if unattested:
            flags.append("phrase_unattested")  # never seen in Tatoeba: a gloss, not a fixed expression
        if unattested or "compositional" in flags:
            tail = True
        drop = weak or a is None or any(x in flags for x in ("proper_noun", "capitalized", "inflected_form",
                                                             "abbrev_or_digit", "suffix", "interjection",
                                                             "blocklist"))
        return {
            "lemma": w, "anchor_cefr": LEVELS[a] if a is not None else "", "bridge_cefr": e["bridge"] or "",
            "freq_cefr": (LEVELS[:4] + ["C1+"])[f] if f is not None else "",
            "freq_rank": r or "", "pos": ",".join(sorted(pos - {"verb_stem"})), "gender": g,
            "play_len": 0 if multi else play_len(w, lang, pos),
            "sources": ",".join(sorted(e["src"])), "flags": ",".join(flags), "keep": int(not drop),
            "tier": "" if drop else ("tail" if tail else "core"),
            "en_senses": e["en"],
        }

    def names_for(k: str) -> list[str]:
        if lang == "tr" and k in stem_inf:
            return [stem_inf[k]]
        return [pronominal(k)]

    existing = en_existing() if lang == "en" else set()
    phrase_hits = attest_phrases(lang, [w for w in cand if " " in w])
    rows: list[dict] = []
    done: set[str] = set()
    if lang != "en":
        # A1–B2: bridge words + frequency-only words inside the A1–B2 rank bands (language-specific words)
        for k in ranked[:cuts[-1]]:
            for nm in names_for(k):
                cand.setdefault(nm, {"lemma": nm, "bridge": None, "en": "", "src": set()})["src"].add("freq")
        for w, e in cand.items():
            rows.append(make_row(w, e))
            done.add(w)
    # C1: next most frequent licensed-source lemmas that are not in the list yet (EN: not in CEFR-J / content.db)
    n_c1 = 0
    for k in ranked[cuts[-1]:] if lang != "en" else ranked:
        if n_c1 >= c1_quota:
            break
        for nm in names_for(k):
            if nm in done or (lang == "en" and lower(nm, lang) in existing):
                continue
            row = make_row(nm, {"lemma": nm, "bridge": None, "en": "", "src": {"freq"}}, c1=True)
            done.add(nm)
            rows.append(row)
            n_c1 += row["keep"]
    if lang == "tr":
        rows = tr_light_verb_compounds(rows, {k for k, v in lex.items() if v - {"proper_noun", "verb_stem"}})
    if lang == "en":
        rows += en_published_rows(rank, lex)
    flags_n = Counter(x for r in rows for x in r["flags"].split(",") if x)
    rows.sort(key=lambda x: (LEVELS.index(x["anchor_cefr"]) if x["anchor_cefr"] in LEVELS else 9,
                             x["freq_rank"] if x["freq_rank"] != "" else 10 ** 9, x["lemma"]))
    out = DER / "candidates" / f"{lang}.tsv"
    out.parent.mkdir(parents=True, exist_ok=True)
    cols = list(rows[0].keys()) if rows else []
    with open(out, "w", encoding="utf-8", newline="") as f:
        f.write(f"# Candidates for target '{lang}' (tools/build_candidates.py). Frequency corpora: {', '.join(used) or '-'}; "
                f"lexemes: {'wikidata' if have_lex else '-'}. keep=0 rows are listed for review only.\n")
        wr = csv.DictWriter(f, cols, delimiter="\t", lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    return {"lang": lang, "rows": rows, "flags": flags_n, "used": used, "have_lex": have_lex, "out": out}


def summary(res: dict, samples: int) -> None:
    rows, lang = res["rows"], res["lang"]
    kept = [r for r in rows if r["tier"] == "core"]
    tail = [r for r in rows if r["tier"] == "tail"]
    print(f"\n== {lang}: {len(rows)} aday, {len(kept)} tutuldu → {res['out'].relative_to(ROOT)}  "
          f"(sıklık: {', '.join(res['used']) or '-'}; lexeme: {'var' if res['have_lex'] else 'yok'})")
    print("   seviye  tümü  tek-kelime  çarka-uygun(3–7)  köprüden  sadece-sıklık")
    for lv in LEVELS:
        g = [r for r in kept if r["anchor_cefr"] == lv]
        if not g:
            continue
        single = [r for r in g if "multiword" not in r["flags"]]
        game = [r for r in single if 3 <= r["play_len"] <= 7]
        br = sum("bridge" in r["sources"] for r in g)
        print(f"   {lv}     {len(g):5}  {len(single):10}  {len(game):16}  {br:8}  {len(g) - br:13}")
    print(f"   ÇEKİRDEK toplam {len(kept)} (tek kelime {sum('multiword' not in r['flags'] for r in kept)}); "
          f"kuyruk (nadir köprü kelimesi, ayrıca tutuldu) {len(tail)}")
    print("   bayraklar:", ", ".join(f"{k} {v}" for k, v in res["flags"].most_common()))
    for lv in LEVELS:
        g = [r["lemma"] for r in kept if r["anchor_cefr"] == lv and "multiword" not in r["flags"]]
        if g:
            step = max(1, len(g) // samples)
            print(f"   {lv} örnek: {', '.join(g[::step][:samples])}")
    dropped = [r for r in rows if not r["keep"]][:: max(1, len(rows) // 400)][:12]
    print("   elenen örnek:", ", ".join(f"{r['lemma']}({r['flags'] or 'seviye yok'})" for r in dropped))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("langs", nargs="*", default=["de", "es", "fr", "tr", "en"])
    ap.add_argument("--c1", type=int, default=1500, help="C1 kotası (kelime)")
    ap.add_argument("--samples", type=int, default=15)
    a = ap.parse_args()
    for lang in a.langs:
        summary(build(lang, a.c1), a.samples)
    write_source_meta()
    return 0


def write_source_meta() -> None:
    """data/derived/candidates/SOURCE.json — provenance for `ingest` (wabeely/sources/candidates.py)."""
    import hashlib  # noqa: PLC0415
    import json  # noqa: PLC0415
    from datetime import datetime, timezone  # noqa: PLC0415
    d = DER / "candidates"
    files = {}
    for p in sorted(d.glob("*.tsv")):
        files[p.name] = {"sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "bytes": p.stat().st_size}
    meta = {
        "source": "candidates",
        "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tool": "tools/build_candidates.py",
        "license": ("Own selection (decision 61). Inputs: concept bridge (own data; levels from CEFR-J 1.5, citation "
                    "required), Tatoeba (CC BY 2.0 FR), Mozilla Common Voice sentences (CC0), Google Books Ngram "
                    "2020 (CC BY 3.0), Wikidata Lexemes (CC0), Zemberek lexicon (Apache 2.0). No share-alike input."),
        "report": "docs/findings/commercial_wordlists_2026-10-17.md",
        "files": files,
    }
    (d / "SOURCE.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
