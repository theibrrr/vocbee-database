"""Stage 1: ingest (no AI).

Reads every enabled source for a target language, normalises headwords and POS,
drops out-of-scope levels (e.g. C2), multi-word expressions, abbreviations,
proper nouns and anything outside the language alphabet, merges duplicate
lemma+pos (keeping the lowest source CEFR) and writes candidate lexemes plus
every rejection (with reason) to pipeline.db.

Idempotent: re-running upserts lexemes by (lang, lemma, pos) so lexeme_ids are
stable; provenance and rejections for the processed sources are rebuilt."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from wabeely import morph
from wabeely.cefr import level_index, normalize_level
from wabeely.config import Config
from wabeely.lang import LanguageProfile, load_language
from wabeely.sources import RawEntry, get_adapter
from wabeely.sources.base import file_sha256, read_source_meta

# Rejection reasons (stable strings, used in reports and tests)
R_EMPTY = "empty"
R_MULTIWORD = "multiword"
R_ABBREVIATION = "abbreviation"
R_PROPER_NOUN = "proper_noun"
R_NON_ALPHA = "non_alpha"
R_UNKNOWN_POS = "unknown_pos"
R_INVALID_CEFR = "invalid_cefr"
R_LEVEL_OUT_OF_SCOPE = "level_out_of_scope"
R_INFLECTED = "inflected_form"


# --------------------------------------------------------------------------
# Headword normalisation (pure functions — unit tested)
# --------------------------------------------------------------------------
def _is_abbreviation_form(v: str) -> bool:
    return "." in v or (len(v) >= 2 and v.isupper())


def _noun_caps_only(v: str, lang: LanguageProfile) -> bool:
    """German capitalization: only the first letter of each word / hyphen part may be upper case."""
    return all(seg[1:] == lang.lower(seg[1:]) for seg in v.replace("-", " ").split())


def classify_variant(v: str, lang: LanguageProfile, abbrev_forms: set[str],
                     allow_multiword: bool = False) -> str | None:
    """Return a rejection reason for a single spelling, or None if it is a valid lemma.
    allow_multiword (source option): fixed expressions are kept for the matching game (tr yardım etmek)."""
    if not v:
        return R_EMPTY
    parts = v.split()
    if len(parts) > 1 and not allow_multiword:
        return R_MULTIWORD
    if _is_abbreviation_form(v):
        return R_ABBREVIATION
    if v != lang.lower(v) and not (lang.nouns_capitalized and _noun_caps_only(v, lang)):
        return R_PROPER_NOUN   # de: "Tisch", "E-Mail", "Rad fahren" are fine; "GmbH" is not
    for part in parts:
        if not lang.lemma_chars_ok(part.replace("'", "").replace("’", "") if len(parts) > 1 else part):
            return R_NON_ALPHA
    if v in abbrev_forms:
        # e.g. "am" in "a.m./A.M./am/AM" — the lower-case form of an abbreviation
        return R_ABBREVIATION
    return None


@dataclass(frozen=True)
class HeadwordResult:
    lemma: str | None
    variants: tuple[str, ...] = ()
    reason: str | None = None
    detail: str | None = None


def normalize_headword(raw: str, lang: LanguageProfile, strategy: str = "first",
                       allow_multiword: bool = False) -> HeadwordResult:
    """'color/colour' -> lemma 'color', variants ('colour',).

    Slash-separated spellings are alternatives. The lemma is the first valid
    spelling (strategy 'first'); other valid spellings are kept as variants.
    If no spelling is valid, the reason of the first spelling is reported."""
    if strategy != "first":
        raise ValueError(f"Unsupported spelling_variant strategy: {strategy!r}")
    raw = (raw or "").strip()
    if not raw:
        return HeadwordResult(None, reason=R_EMPTY)
    parts = [p.strip() for p in raw.split("/") if p.strip()]
    abbrev_forms = {lang.lower(p).replace(".", "") for p in parts if _is_abbreviation_form(p)}

    valid: list[str] = []
    reasons: list[tuple[str, str]] = []
    for p in parts:
        reason = classify_variant(p, lang, abbrev_forms, allow_multiword)
        if reason is None:
            if p not in valid:
                valid.append(p)
        else:
            reasons.append((p, reason))
    if not valid:
        first, reason = reasons[0]
        return HeadwordResult(None, reason=reason, detail=first)
    return HeadwordResult(valid[0], variants=tuple(valid[1:]))


# --------------------------------------------------------------------------
# Candidate building
# --------------------------------------------------------------------------
@dataclass
class Candidate:
    lang: str
    lemma: str
    pos: str
    source_cefr: str
    variants: list[str] = field(default_factory=list)
    provenance: list[tuple[str, str, str, str | None]] = field(default_factory=list)
    extra: dict = field(default_factory=dict)
    # (source, raw_headword, raw_pos, source_cefr)


@dataclass
class Rejection:
    source: str
    lang: str
    raw_headword: str
    raw_pos: str | None
    raw_cefr: str | None
    reason: str
    detail: str | None = None


def build_candidates(
    entries: Iterable[tuple[RawEntry, list[str]]],
    lang: LanguageProfile,
    strategy: str = "first",
    inflection_sources: set[str] | None = None,
    blocked_forms: dict[str, list[str]] | None = None,
) -> tuple[dict[tuple[str, str], Candidate], list[Rejection], int]:
    """entries: (raw entry, allowed CEFR levels for that source[, source options dict]).

    Returns (candidates keyed by (lemma, pos), rejections, merged_duplicates)."""
    candidates: dict[tuple[str, str], Candidate] = {}
    rejections: list[Rejection] = []
    merged = 0

    for item in entries:
        e, allowed_levels = item[0], item[1]
        opts = item[2] if len(item) > 2 else {}
        def reject(reason: str, detail: str | None = None) -> None:
            rejections.append(Rejection(e.source, lang.code, e.headword, e.pos, e.cefr, reason, detail))

        level = normalize_level(e.cefr)
        if level is None:
            reject(R_INVALID_CEFR, e.cefr)
            continue
        if level not in allowed_levels:
            reject(R_LEVEL_OUT_OF_SCOPE, level)
            continue
        pos = lang.normalize_pos(e.pos) if e.pos else None
        if pos is None:
            reject(R_UNKNOWN_POS, e.pos)
            continue
        hw = normalize_headword(e.headword, lang, strategy, bool(opts.get("allow_multiword")))
        if hw.lemma is None:
            reject(hw.reason or R_EMPTY, hw.detail)
            continue

        key = (hw.lemma, pos)
        prov = (e.source, e.headword, e.pos, level)
        cand = candidates.get(key)
        if cand is None:
            candidates[key] = Candidate(lang.code, hw.lemma, pos, level, list(hw.variants), [prov], dict(e.extra))
        else:
            for k, v in e.extra:
                cand.extra.setdefault(k, v)
            merged += 1
            if level_index(level) < level_index(cand.source_cefr):
                cand.source_cefr = level
            for v in hw.variants:
                if v not in cand.variants and v != cand.lemma:
                    cand.variants.append(v)
            if prov not in cand.provenance:
                cand.provenance.append(prov)

    merged += fold_spelling_variants(candidates)
    rejections += reject_inflections(candidates, lang, inflection_sources or set(), blocked_forms or {})
    return candidates, rejections, merged


def reject_inflections(candidates: dict[tuple[str, str], Candidate], lang: LanguageProfile,
                       inflection_sources: set[str], blocked_forms: dict[str, list[str]]) -> list[Rejection]:
    """Only lemmas are kept.
    * blocked_forms (languages/<code>.yaml, e.g. en verb: am, is, was...) are always dropped.
    * candidates coming ONLY from uncurated sources (config `reject_inflections: true`,
      e.g. Openjam's 'promising'/verb) are dropped when they are an inflected form of
      another candidate with the same POS. Curated lists (CEFR-J 'found', 'glasses')
      are trusted."""
    inflected_of: dict[tuple[str, str], str] = {}
    for (lemma, pos) in candidates:
        for f in morph.forms(lang.code, lemma, pos):
            if f != lemma:
                inflected_of.setdefault((f, pos), lemma)
    out: list[Rejection] = []
    for key in sorted(candidates):
        lemma, pos = key
        c = candidates[key]
        blocked = lemma in set(blocked_forms.get(pos, []))
        only_uncurated = all(p[0] in inflection_sources for p in c.provenance)
        base = inflected_of.get(key)
        if blocked or (only_uncurated and base is not None):
            candidates.pop(key)
            for src, raw_hw, raw_pos, lv in c.provenance:
                out.append(Rejection(src, lang.code, raw_hw, raw_pos, lv, R_INFLECTED,
                                     "blocked form" if blocked else f"form of {base}"))
    return out


def fold_spelling_variants(candidates: dict[tuple[str, str], Candidate]) -> int:
    """A candidate whose lemma is a known spelling variant of another candidate
    with the same POS (e.g. Openjam 'centre' vs CEFR-J 'center/centre') is merged
    into that primary spelling. Returns the number of folded candidates."""
    variant_to_primary: dict[str, str] = {}
    for c in candidates.values():
        for v in c.variants:
            variant_to_primary.setdefault(v, c.lemma)
    folded = 0
    for key in sorted(candidates):
        lemma, pos = key
        primary = variant_to_primary.get(lemma)
        if primary is None or primary == lemma or (primary, pos) not in candidates or key not in candidates:
            continue
        src = candidates.pop(key)
        dst = candidates[(primary, pos)]
        if level_index(src.source_cefr) < level_index(dst.source_cefr):
            dst.source_cefr = src.source_cefr
        for p in src.provenance:
            if p not in dst.provenance:
                dst.provenance.append(p)
        folded += 1
    return folded


# --------------------------------------------------------------------------
# Stage runner
# --------------------------------------------------------------------------
@dataclass
class IngestResult:
    lang: str
    sources: list[str]
    raw_rows: int
    candidates: int
    new_lexemes: int
    words: int
    new_words: int
    merged_duplicates: int
    rejections_by_reason: dict[str, int]
    by_level: dict[str, int]
    game_length_ok: int
    warnings: list[str]


def fits_wheel(lang: LanguageProfile, lemma: str, pos: set[str], cfg: Config) -> bool:
    """The wheel uses play_form (decision 58): fr café → CAFE, tr gelmek (verb) → GEL. Same as the old
    alphabet + length test for English."""
    return lang.play_form(lemma, pos, cfg.word_min_len, cfg.word_max_len) is not None


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _upsert_words(conn: sqlite3.Connection, lang_code: str, lang: LanguageProfile,
                  candidates: dict[tuple[str, str], Candidate], cfg: Config, now: str) -> dict[str, int]:
    """One `words` row per written form; its POS list (with source CEFR) feeds the
    sense prompt. Returns lemma -> word_id. Ids are stable across re-ingests."""
    by_lemma: dict[str, list[Candidate]] = {}
    for (lemma, _pos), c in candidates.items():
        by_lemma.setdefault(lemma, []).append(c)
    ids: dict[str, int] = {}
    for lemma in sorted(by_lemma):
        cs = sorted(by_lemma[lemma], key=lambda c: (level_index(c.source_cefr), c.pos))
        pos_list = [{"pos": c.pos, "source_cefr": c.source_cefr} for c in cs]
        game_ok = int(fits_wheel(lang, lemma, {c.pos for c in cs}, cfg))
        extra: dict = {}
        for c in cs:
            for k, v in c.extra.items():
                extra.setdefault(k, v)
        conn.execute(
            """INSERT INTO words(lang, lemma, source_cefr, pos_list, game_length_ok, created_at, extra)
               VALUES (?,?,?,?,?,?,?)
               ON CONFLICT(lang, lemma) DO UPDATE SET source_cefr=excluded.source_cefr,
                 pos_list=excluded.pos_list, game_length_ok=excluded.game_length_ok, extra=excluded.extra""",
            (lang_code, lemma, cs[0].source_cefr, json.dumps(pos_list), game_ok, now,
             json.dumps(extra, ensure_ascii=False) if extra else None),
        )
        wid = conn.execute("SELECT word_id FROM words WHERE lang=? AND lemma=?", (lang_code, lemma)).fetchone()[0]
        ids[lemma] = wid
        conn.execute(
            "INSERT OR IGNORE INTO stage_status(entity, entity_id, stage, status, updated_at) "
            "VALUES ('word', ?, 'senses', 'pending', ?)", (wid, now))
    return ids


def run_ingest(cfg: Config, conn: sqlite3.Connection, lang_code: str | None = None) -> IngestResult:
    lang_code = lang_code or cfg.target_lang
    lang = load_language(lang_code, cfg.path("languages_dir"))
    scope = set(cfg.cefr_levels)
    warnings: list[str] = []

    enabled = [s for s in cfg.sources_for(lang_code) if s.get("enabled", True)]
    if not enabled:
        raise RuntimeError(f"No enabled sources for language {lang_code!r} in config.yaml")

    entries: list[tuple[RawEntry, list[str]]] = []
    source_rows = []
    for s in enabled:
        path = Path(s["path"])
        path = path if path.is_absolute() else cfg.root / path
        if not path.exists():
            raise FileNotFoundError(f"Source file missing for {s['name']}: {path}")
        meta = read_source_meta(path)
        sha = file_sha256(path)
        if meta.get("sha256") and meta["sha256"] != sha:
            warnings.append(f"{s['name']}: sha256 SOURCE.json ile uyuşmuyor (dosya değişmiş olabilir)")
        allowed = [lv for lv in s.get("levels", cfg.cefr_levels) if lv in scope]
        adapter = get_adapter(s["adapter"])
        opts = {"allow_multiword": bool(s.get("allow_multiword"))}
        for e in adapter.read(path, s["name"]):
            entries.append((e, allowed, opts))
        source_rows.append((s["name"], lang_code, str(path.relative_to(cfg.root)) if path.is_relative_to(cfg.root) else str(path),
                            meta.get("url"), meta.get("license"), sha, meta.get("downloaded_at")))

    inflection_sources = {s["name"] for s in enabled if s.get("reject_inflections")}
    candidates, rejections, merged = build_candidates(entries, lang, cfg.spelling_variant,
                                                      inflection_sources, lang.blocked_forms)
    now = _now()
    names = [r[0] for r in source_rows]

    with conn:
        for row in source_rows:
            conn.execute(
                """INSERT INTO sources(source, lang, path, url, license, sha256, downloaded_at, ingested_at)
                   VALUES (?,?,?,?,?,?,?,?)
                   ON CONFLICT(source) DO UPDATE SET lang=excluded.lang, path=excluded.path, url=excluded.url,
                     license=excluded.license, sha256=excluded.sha256,
                     downloaded_at=excluded.downloaded_at, ingested_at=excluded.ingested_at""",
                (*row, now),
            )
        # disabled sources (Openjam, decisions 60/61) lose their provenance too: their words stop being "active"
        # (not selected by run, not exported); rows and ids stay, re-enabling the source brings them back
        disabled = [s["name"] for s in cfg.sources_for(lang_code) if not s.get("enabled", True)]
        q = ",".join("?" * len(names + disabled))
        conn.execute(f"DELETE FROM ingest_rejections WHERE source IN ({q})", names + disabled)
        conn.execute(f"DELETE FROM lexeme_sources WHERE source IN ({q})", names + disabled)

        before = conn.execute("SELECT COUNT(*) FROM lexemes WHERE lang=?", (lang_code,)).fetchone()[0]
        words_before = conn.execute("SELECT COUNT(*) FROM words WHERE lang=?", (lang_code,)).fetchone()[0]
        word_ids = _upsert_words(conn, lang_code, lang, candidates, cfg, now)
        for key in sorted(candidates):
            c = candidates[key]
            game_ok = int(fits_wheel(lang, c.lemma, {c.pos}, cfg))
            conn.execute(
                """INSERT INTO lexemes(word_id, lang, lemma, pos, source_cefr, variants, game_length_ok, created_at)
                   VALUES (?,?,?,?,?,?,?,?)
                   ON CONFLICT(lang, lemma, pos) DO UPDATE SET word_id=excluded.word_id,
                     source_cefr=excluded.source_cefr, variants=excluded.variants,
                     game_length_ok=excluded.game_length_ok""",
                (word_ids[c.lemma], c.lang, c.lemma, c.pos, c.source_cefr,
                 json.dumps(c.variants, ensure_ascii=False), game_ok, now),
            )
            lexeme_id = conn.execute(
                "SELECT lexeme_id FROM lexemes WHERE lang=? AND lemma=? AND pos=?", (c.lang, c.lemma, c.pos)
            ).fetchone()[0]
            conn.executemany(
                "INSERT OR IGNORE INTO lexeme_sources(lexeme_id, source, raw_headword, raw_pos, source_cefr) VALUES (?,?,?,?,?)",
                [(lexeme_id, *p) for p in c.provenance],
            )
        conn.executemany(
            "INSERT INTO ingest_rejections(source, lang, raw_headword, raw_pos, raw_cefr, reason, detail) VALUES (?,?,?,?,?,?,?)",
            [(r.source, r.lang, r.raw_headword, r.raw_pos, r.raw_cefr, r.reason, r.detail) for r in rejections],
        )
        after = conn.execute("SELECT COUNT(*) FROM lexemes WHERE lang=?", (lang_code,)).fetchone()[0]
        words_after = conn.execute("SELECT COUNT(*) FROM words WHERE lang=?", (lang_code,)).fetchone()[0]
        orphans = conn.execute(
            "SELECT COUNT(*) FROM lexemes l WHERE lang=? AND NOT EXISTS (SELECT 1 FROM lexeme_sources s WHERE s.lexeme_id=l.lexeme_id)",
            (lang_code,),
        ).fetchone()[0]
        if orphans:
            warnings.append(f"{orphans} lexeme artık hiçbir etkin kaynakta yok (silinmedi; id'ler sabit kalır)")

    reasons: dict[str, int] = {}
    for r in rejections:
        reasons[r.reason] = reasons.get(r.reason, 0) + 1
    by_level: dict[str, int] = {}
    for c in candidates.values():
        by_level[c.source_cefr] = by_level.get(c.source_cefr, 0) + 1

    return IngestResult(
        lang=lang_code,
        sources=names,
        raw_rows=len(entries),
        candidates=len(candidates),
        new_lexemes=after - before,
        words=len(word_ids),
        new_words=words_after - words_before,
        merged_duplicates=merged,
        rejections_by_reason=dict(sorted(reasons.items(), key=lambda kv: -kv[1])),
        by_level=dict(sorted(by_level.items())),
        game_length_ok=sum(fits_wheel(lang, c.lemma, {c.pos}, cfg) for c in candidates.values()),
        warnings=warnings,
    )
