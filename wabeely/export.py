"""`python -m wabeely export`: build dist/content.db (the database shipped in the app).

Only approved, complete senses go in: senses whose content stage is `done` and
that have a definition, an example and a primary translation for every native
language. IDs come from the permanent registry (wabeely/ids.py).

Layers (content schema v2):
  system     meta, languages, attributions
  concept    concepts                       language-independent meanings
  lexicon    words, senses, definitions, examples        (target-language content)
  bridge     translations, example_translations           (native-language content)
  hints      hint_types, hints               ★ ladder: definition → cloze → native definition → native example
  curriculum curricula, curriculum_items     (empty until the curriculum stage exists)
  game       puzzles, puzzle_words, puzzle_bonus_words  (empty until the puzzles stage exists)

Monetisation (free / ad / coins per hint type) is decided in the app, not here.
"""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from wabeely import checks, db, hints, morph
from wabeely.config import Config
from wabeely.ids import IdRegistry
from wabeely.lang import load_language
from wabeely.sources.base import read_source_meta

CONTENT_SCHEMA_VERSION = "2"

CONTENT_SCHEMA = """
PRAGMA foreign_keys = ON;

-- ---------------------------------------------------------------- system
CREATE TABLE meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE languages (
    code      TEXT PRIMARY KEY,          -- 'en', 'tr', ...
    name      TEXT NOT NULL,             -- own name: 'Türkçe'
    name_en   TEXT NOT NULL,
    alphabet  TEXT NOT NULL,             -- letters allowed on the wheel
    is_target INTEGER NOT NULL,          -- has words/senses/puzzles in this file
    is_native INTEGER NOT NULL           -- translations into this language exist
);
CREATE TABLE attributions (
    source   TEXT PRIMARY KEY,
    name     TEXT,
    url      TEXT,
    license  TEXT,
    citation TEXT
);

-- ---------------------------------------------------------------- concept
CREATE TABLE concepts (
    concept_id  INTEGER PRIMARY KEY,
    concept_key TEXT NOT NULL UNIQUE,    -- 'en.bank.money_institution'
    gloss_en    TEXT NOT NULL,
    ili         TEXT                     -- optional CILI id (Open Multilingual Wordnet)
);

-- ---------------------------------------------------------------- lexicon (target language)
CREATE TABLE words (
    word_id   INTEGER PRIMARY KEY,
    lang      TEXT NOT NULL REFERENCES languages(code),
    lemma     TEXT NOT NULL,             -- 'bank'
    play_form TEXT,                      -- 'BANK' on the wheel/grid; NULL if it does not fit the wheel
    freq_rank INTEGER,
    UNIQUE (lang, lemma)
);
CREATE TABLE senses (
    sense_id      INTEGER PRIMARY KEY,   -- the learning unit; user.db refers to it
    word_id       INTEGER NOT NULL REFERENCES words(word_id),
    concept_id    INTEGER NOT NULL REFERENCES concepts(concept_id),
    sense_key     TEXT NOT NULL,         -- 'money_institution'
    pos           TEXT NOT NULL,         -- 'noun'
    cefr          TEXT NOT NULL CHECK (cefr IN ('A1','A2','B1','B2','C1')),
    game_eligible INTEGER NOT NULL CHECK (game_eligible IN (0,1)),
    commonness    REAL,                  -- 1 = most common sense of the word
    grammar       TEXT,                  -- JSON, e.g. {"gender": "f"} for German; NULL for English
    status        TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','retired')),
    UNIQUE (word_id, sense_key),
    UNIQUE (word_id, concept_id)
);
CREATE TABLE definitions (
    sense_id INTEGER NOT NULL REFERENCES senses(sense_id),
    lang     TEXT NOT NULL REFERENCES languages(code),
    text     TEXT NOT NULL,
    PRIMARY KEY (sense_id, lang)
);
CREATE TABLE examples (
    example_id INTEGER PRIMARY KEY,
    sense_id   INTEGER NOT NULL REFERENCES senses(sense_id),
    lang       TEXT NOT NULL REFERENCES languages(code),
    rank       INTEGER NOT NULL,         -- 1 = shown on the card and in the puzzle summary
    text       TEXT NOT NULL,
    UNIQUE (sense_id, lang, rank)
);

-- ---------------------------------------------------------------- bridge (native language)
CREATE TABLE translations (
    sense_id    INTEGER NOT NULL REFERENCES senses(sense_id),
    native_lang TEXT NOT NULL REFERENCES languages(code),
    rank        INTEGER NOT NULL,        -- 1 = primary
    text        TEXT NOT NULL,
    PRIMARY KEY (sense_id, native_lang, rank)
);
CREATE TABLE example_translations (
    example_id  INTEGER NOT NULL REFERENCES examples(example_id),
    native_lang TEXT NOT NULL REFERENCES languages(code),
    text        TEXT NOT NULL,
    PRIMARY KEY (example_id, native_lang)
);

-- ---------------------------------------------------------------- hints (★)
CREATE TABLE hint_types (
    hint_type     TEXT PRIMARY KEY,      -- 'definition' | 'translation' | 'cloze'
    text_lang     TEXT NOT NULL CHECK (text_lang IN ('target','native')),
    default_order INTEGER NOT NULL UNIQUE,
    strength      INTEGER NOT NULL       -- 1 gives little away … 3 a lot
);
CREATE TABLE hints (
    sense_id   INTEGER NOT NULL REFERENCES senses(sense_id),
    hint_type  TEXT NOT NULL REFERENCES hint_types(hint_type),
    lang       TEXT NOT NULL REFERENCES languages(code),
    text       TEXT NOT NULL,
    gives_away INTEGER NOT NULL DEFAULT 0 CHECK (gives_away IN (0,1)),  -- nearly spells the answer
    PRIMARY KEY (sense_id, hint_type, lang)
);

-- ---------------------------------------------------------------- curriculum (filled by a later stage)
CREATE TABLE curricula (
    curriculum_id TEXT PRIMARY KEY,      -- 'en_A2_core_v1'
    lang          TEXT NOT NULL REFERENCES languages(code),
    cefr          TEXT NOT NULL,
    track         TEXT NOT NULL,         -- 'core' | 'expansion'
    version       INTEGER NOT NULL,
    frozen_at     TEXT
);
CREATE TABLE curriculum_items (
    curriculum_id TEXT NOT NULL REFERENCES curricula(curriculum_id),
    sense_id      INTEGER NOT NULL REFERENCES senses(sense_id),
    ordinal       INTEGER NOT NULL,
    PRIMARY KEY (curriculum_id, sense_id)
);

-- ---------------------------------------------------------------- game (filled by a later stage)
CREATE TABLE puzzles (
    puzzle_id INTEGER PRIMARY KEY,
    lang      TEXT NOT NULL REFERENCES languages(code),
    cefr      TEXT NOT NULL,
    wheel     TEXT NOT NULL,
    rows      INTEGER NOT NULL,
    cols      INTEGER NOT NULL,
    quality   REAL NOT NULL
);
CREATE TABLE puzzle_words (
    puzzle_id  INTEGER NOT NULL REFERENCES puzzles(puzzle_id),
    sense_id   INTEGER NOT NULL REFERENCES senses(sense_id),
    answer     TEXT NOT NULL,
    row        INTEGER NOT NULL,
    col        INTEGER NOT NULL,
    direction  TEXT NOT NULL CHECK (direction IN ('across','down')),
    level_role TEXT NOT NULL CHECK (level_role IN ('target','lower','upper')),
    PRIMARY KEY (puzzle_id, sense_id),
    UNIQUE (puzzle_id, answer)
);
CREATE TABLE puzzle_bonus_words (
    puzzle_id INTEGER NOT NULL REFERENCES puzzles(puzzle_id),
    word_id   INTEGER NOT NULL REFERENCES words(word_id),
    PRIMARY KEY (puzzle_id, word_id)
);

CREATE INDEX idx_senses_word      ON senses(word_id);
CREATE INDEX idx_senses_level     ON senses(cefr, game_eligible, status);
CREATE INDEX idx_senses_concept   ON senses(concept_id);
CREATE INDEX idx_examples_sense   ON examples(sense_id);
CREATE INDEX idx_puzzles_level    ON puzzles(lang, cefr);
CREATE INDEX idx_puzzle_words_sense ON puzzle_words(sense_id);
"""


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def exportable_senses(conn: sqlite3.Connection, target: str, natives: list[str],
                      skip: frozenset = frozenset(), levels: list[str] | None = None) -> tuple[list[sqlite3.Row], dict]:
    """Approved senses with complete content. Returns (rows, skipped-counts)."""
    rows = conn.execute(
        """SELECT s.*, w.lemma, w.lang, w.game_length_ok, c.concept_key, c.gloss_en, c.ili, st.status AS content_status
           FROM senses s JOIN words w USING(word_id)
           LEFT JOIN concepts c ON c.concept_id = s.concept_id
           LEFT JOIN stage_status st ON st.entity='sense' AND st.entity_id=s.sense_id AND st.stage='content'
           WHERE w.lang=? ORDER BY w.lemma, s.commonness, s.sense_id""", (target,)).fetchall()
    out, skipped = [], {"content_not_done": 0, "missing_text": 0, "no_concept": 0, "content_skip": 0,
                        "level_excluded": 0}
    for r in rows:
        if r["lemma"].lower() in skip:
            skipped["content_skip"] += 1
            continue
        if levels and r["cefr"] not in levels:      # export.levels (karar 54: C1 şimdilik dışarıda)
            skipped["level_excluded"] += 1
            continue
        if r["content_status"] != "done":
            skipped["content_not_done"] += 1
            continue
        if r["concept_key"] is None:
            skipped["no_concept"] += 1
            continue
        sid = r["sense_id"]
        has_def = conn.execute("SELECT 1 FROM definitions WHERE sense_id=? AND lang=?", (sid, target)).fetchone()
        has_ex = conn.execute("SELECT 1 FROM examples WHERE sense_id=? AND lang=?", (sid, target)).fetchone()
        has_tr = all(conn.execute("SELECT 1 FROM translations WHERE sense_id=? AND lang=? AND is_primary=1",
                                  (sid, n)).fetchone() for n in natives)
        if not (has_def and has_ex and has_tr):
            skipped["missing_text"] += 1
            continue
        out.append(r)
    return out, skipped


def distinct_primaries(entries: list[tuple[int, list[str]]], norm, gives_away) -> tuple[dict[int, list[str]], list[int]]:
    """One word, one native language. entries = (sense_id, translations in rank order), most
    common sense first. When a sense's primary is already the primary of a more common
    sibling and one of its own (validated) alternatives is still free and does not give
    the answer away, that alternative becomes the primary — the hint and the summary then
    tell the senses apart (pilot 5: head 'leader' baş → yönetici, face 'surface' yüz →
    ön yüz). Returns the reordered lists and the sense_ids that changed."""
    used: set[str] = set()
    out: dict[int, list[str]] = {}
    changed: list[int] = []
    for sid, trs in entries:
        trs = list(trs)
        if trs and norm(trs[0]) in used:
            for i, t in enumerate(trs[1:], start=1):
                if norm(t) not in used and not gives_away(t):
                    trs = [t] + trs[:i] + trs[i + 1:]
                    changed.append(sid)
                    break
        if trs:
            used.add(norm(trs[0]))
        out[sid] = trs
    return out, changed


def build_content_db(cfg: Config, conn: sqlite3.Connection, out_path: Path, registry: IdRegistry) -> dict:
    target = cfg.target_lang
    natives = cfg.native_langs
    tlang = load_language(target, cfg.path("languages_dir"))
    levels = cfg.raw.get("export", {}).get("levels") or None
    senses, skipped = exportable_senses(conn, target, natives, tlang.content_skip, levels)
    # ordinary words of the target language (lemmas + forms): only these get lower-cased
    # at the start of a definition by tidy_definition
    known: set[str] = set()
    for (lemma,) in conn.execute("SELECT lemma FROM words WHERE lang=?", (target,)):
        known |= {f.lower() for f in morph.forms(target, lemma, None)}

    if out_path.exists():
        out_path.unlink()
    out = sqlite3.connect(str(out_path))
    out.executescript(CONTENT_SCHEMA)
    stats = {"senses": 0, "words": 0, "concepts": 0, "examples": 0, "translations": 0, "hints": 0,
             "hints_gives_away": 0, "cloze_missing": [], "skipped": skipped, "primary_promoted": []}

    # translations in rank order. export.distinct_primaries (off since the 500-word scale test,
    # decision 47): sibling senses get distinct primaries where a validated alternative allows it.
    # At scale it chose a worse word about half the time (family 'aile' → 'grup', devil 'şeytan'
    # → 'canavar', wrong 'yanlış' → 'kötü'); translate.v3 already sees the other senses.
    promote = bool(cfg.raw.get("export", {}).get("distinct_primaries", False))
    tr_lists: dict[tuple[int, str], list[str]] = {}
    by_word: dict[int, list[sqlite3.Row]] = {}
    for r in senses:                               # ordered by lemma, commonness, sense_id
        by_word.setdefault(r["word_id"], []).append(r)
    for n in natives:
        nlp = load_language(n, cfg.path("languages_dir"))
        for rs in by_word.values():
            lemma = rs[0]["lemma"]
            entries = [(r["sense_id"], [t for (t,) in conn.execute(
                "SELECT text FROM translations WHERE sense_id=? AND lang=? ORDER BY is_primary DESC, rowid",
                (r["sense_id"], n))]) for r in rs]
            if promote:
                res, changed = distinct_primaries(entries, lambda t: checks.normalize_for_compare(t, nlp),
                                                  lambda t, lemma=lemma: hints.translation_gives_away(t, lemma))
            else:
                res, changed = dict(entries), []
            for sid, trs in res.items():
                tr_lists[(sid, n)] = trs
            before = dict(entries)
            for sid in changed:
                key = next(r["sense_key"] for r in rs if r["sense_id"] == sid)
                stats["primary_promoted"].append(f"{lemma}:{key} ({n}) {before[sid][0]} → {res[sid][0]}")

    with out:
        # system -------------------------------------------------------
        for code in [target] + [n for n in natives if n != target]:
            lp = load_language(code, cfg.path("languages_dir"))
            out.execute("INSERT INTO languages VALUES (?,?,?,?,?,?)",
                        (code, lp.name, lp.name_en, lp.alphabet, int(code == target), int(code in natives)))
        for s in cfg.sources_for(target):
            if not s.get("enabled", True):
                continue
            path = Path(s["path"]) if Path(s["path"]).is_absolute() else cfg.root / s["path"]
            meta = read_source_meta(path) if path.exists() else {}
            out.execute("INSERT INTO attributions VALUES (?,?,?,?,?)",
                        (s["name"], meta.get("name"), meta.get("url"), meta.get("license"), meta.get("citation")))
        out.execute("INSERT INTO attributions VALUES (?,?,?,?,?)",
                    ("wabeely", "Wabeely content pipeline", None, None,
                     "Senses, definitions, example sentences, translations and hints were written for Wabeely "
                     "(two independent AI models + arbiter + human review); no dictionary text was copied."))
        for ht, text_lang, order, strength in hints.HINT_TYPES:
            out.execute("INSERT INTO hint_types VALUES (?,?,?,?)", (ht, text_lang, order, strength))

        # lexicon ------------------------------------------------------
        word_ids: dict[int, int] = {}
        concept_ids: dict[str, int] = {}
        for r in senses:
            lemma = r["lemma"]
            if r["word_id"] not in word_ids:
                wid = registry.get("word", f"{target}:{lemma}")
                play = tlang.upper(lemma) if r["game_length_ok"] else None
                out.execute("INSERT INTO words(word_id, lang, lemma, play_form, freq_rank) VALUES (?,?,?,?,?)",
                            (wid, target, lemma, play, None))
                word_ids[r["word_id"]] = wid
                stats["words"] += 1
            ck = r["concept_key"]
            if ck not in concept_ids:
                cid = registry.get("concept", ck)
                out.execute("INSERT INTO concepts(concept_id, concept_key, gloss_en, ili) VALUES (?,?,?,?)",
                            (cid, ck, r["gloss_en"], r["ili"]))
                concept_ids[ck] = cid
                stats["concepts"] += 1
            sense_nat = f"{target}:{lemma}:{r['sense_key']}"
            sid_out = registry.get("sense", sense_nat)
            out.execute(
                """INSERT INTO senses(sense_id, word_id, concept_id, sense_key, pos, cefr, game_eligible, commonness,
                     grammar, status) VALUES (?,?,?,?,?,?,?,?,NULL,'active')""",
                (sid_out, word_ids[r["word_id"]], concept_ids[ck], r["sense_key"], r["pos"], r["cefr"],
                 int(bool(r["game_eligible"])), r["commonness"]))
            stats["senses"] += 1

            sid = r["sense_id"]
            d = checks.tidy_definition(
                conn.execute("SELECT text FROM definitions WHERE sense_id=? AND lang=?", (sid, target)).fetchone()[0], known)
            out.execute("INSERT INTO definitions VALUES (?,?,?)", (sid_out, target, d))
            ex = conn.execute("SELECT text, form_used FROM examples WHERE sense_id=? AND lang=? ORDER BY example_id",
                              (sid, target)).fetchall()
            for rank, e in enumerate(ex, start=1):
                eid = registry.get("example", f"{sense_nat}#{rank}")
                out.execute("INSERT INTO examples VALUES (?,?,?,?,?)", (eid, sid_out, target, rank, e["text"]))
                stats["examples"] += 1

            # bridge ---------------------------------------------------
            primaries = {}
            for n in natives:
                trs = tr_lists[(sid, n)]
                for rank, t in enumerate(trs, start=1):
                    out.execute("INSERT INTO translations VALUES (?,?,?,?)", (sid_out, n, rank, t))
                    stats["translations"] += 1
                primaries[n] = trs[0]

            # hints ----------------------------------------------------
            rows = [(sid_out, "definition", target, d, int(hints.definition_gives_away(d, target, lemma)))]
            for n, t in primaries.items():
                rows.append((sid_out, "translation", n, t, int(hints.translation_gives_away(t, lemma))))
            cz = hints.cloze(ex[0]["text"], target, lemma, ex[0]["form_used"]) if ex else None
            if cz:
                rows.append((sid_out, "cloze", target, cz, int(hints.cloze_gives_away(cz, target, lemma))))
            else:
                stats["cloze_missing"].append(sense_nat)
            out.executemany("INSERT INTO hints VALUES (?,?,?,?,?)", rows)
            stats["hints"] += len(rows)
            stats["hints_gives_away"] += sum(x[4] for x in rows)

        # meta ---------------------------------------------------------
        prompt_versions = dict(cfg.raw.get("prompts", {}))
        models = {k: v.get("model") for k, v in cfg.raw.get("providers", {}).items()}
        meta = {
            "content_schema_version": CONTENT_SCHEMA_VERSION,
            "content_version": str(cfg.raw.get("export", {}).get("content_version", "dev")),
            "built_at": _now(),
            "target_lang": target,
            "native_langs": json.dumps(natives),
            "prompt_versions": json.dumps(prompt_versions, sort_keys=True),
            "models": json.dumps(models, sort_keys=True),
            "counts": json.dumps({k: stats[k] for k in ("words", "senses", "concepts", "examples",
                                                        "translations", "hints")}, sort_keys=True),
        }
        out.executemany("INSERT INTO meta VALUES (?,?)", sorted(meta.items()))

    # integrity ---------------------------------------------------------
    fk = out.execute("PRAGMA foreign_key_check").fetchall()
    ic = out.execute("PRAGMA integrity_check").fetchone()[0]
    stats["foreign_key_problems"] = len(fk)
    stats["integrity"] = ic
    out.execute("VACUUM")
    out.close()
    return stats


def write_summary(content_path: Path, summary_path: Path, stats: dict, sample: int = 15) -> None:
    """Human-readable preview: counts + a few senses as the app would show them."""
    c = sqlite3.connect(str(content_path))
    c.row_factory = sqlite3.Row
    meta = dict(c.execute("SELECT key, value FROM meta").fetchall())
    natives = json.loads(meta["native_langs"])
    lines = [f"content.db özeti — {meta['built_at']}  (sürüm {meta['content_version']}, şema {meta['content_schema_version']})",
             ""]
    for t in ("words", "senses", "concepts", "definitions", "examples", "translations", "hints"):
        lines.append(f"  {t:14} {c.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]}")
    lines.append("  seviyeye göre: " + ", ".join(f"{r[0]} {r[1]}" for r in c.execute(
        "SELECT cefr, COUNT(*) FROM senses GROUP BY cefr ORDER BY cefr")))
    lines.append("  oyuna uygun (game_eligible=1): " + str(c.execute(
        "SELECT COUNT(*) FROM senses WHERE game_eligible=1").fetchone()[0]))
    lines.append(f"  ele veren ipucu (gives_away=1): {stats['hints_gives_away']}")
    if stats.get("primary_promoted"):
        lines.append(f"  kardeş anlamdan ayırmak için birincil karşılığı değişen: {len(stats['primary_promoted'])}")
        for x in stats["primary_promoted"]:
            lines.append(f"     {x}")
    if stats["cloze_missing"]:
        lines.append(f"  boşluklu cümle üretilemeyen: {len(stats['cloze_missing'])} → {', '.join(stats['cloze_missing'][:10])}")
    sk = stats["skipped"]
    lines.append(f"  dışarıda kalan anlam: içerik bitmemiş/incelemede {sk['content_not_done']}, eksik metin {sk['missing_text']}, "
                 f"content_skip {sk.get('content_skip', 0)}, seviye dışı (export.levels) {sk.get('level_excluded', 0)}")
    lines.append("")
    lines.append(f"İlk {sample} anlam (★ ipucu sırası: tarif → boşluklu cümle → ana dilde tarif → ana dilde örnek; karşılık):")
    for s in c.execute("""SELECT s.sense_id, w.lemma, w.play_form, s.pos, s.cefr, s.sense_key FROM senses s
                          JOIN words w USING(word_id) ORDER BY w.lemma, s.commonness LIMIT ?""", (sample,)):
        lines.append("")
        lines.append(f"[{s['sense_id']}] {s['play_form'] or s['lemma']}  ({s['pos']} · {s['cefr']} · {s['sense_key']})")
        for h in c.execute("""SELECT h.hint_type, h.lang, h.text, h.gives_away FROM hints h JOIN hint_types t USING(hint_type)
                              WHERE h.sense_id=? ORDER BY t.default_order, h.lang""", (s["sense_id"],)):
            flag = "  [ele veriyor]" if h["gives_away"] else ""
            lines.append(f"   ipucu {h['hint_type']:11} {h['lang']}: {h['text']}{flag}")
        ex = c.execute("SELECT e.text FROM examples e JOIN senses x USING(sense_id) JOIN words w USING(word_id) "
                       "WHERE e.sense_id=? AND e.rank=1 AND e.lang=w.lang", (s["sense_id"],)).fetchone()
        for n in natives:
            t = c.execute("SELECT group_concat(text, ' / ') FROM translations WHERE sense_id=? AND native_lang=?",
                          (s["sense_id"], n)).fetchone()[0]
            lines.append(f"   özet  {n}: {t}  |  {ex[0] if ex else ''}")
    c.close()
    summary_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_export(cfg: Config) -> int:
    if cfg.raw.get("export", {}).get("targets") and not cfg.raw.get("active_target"):
        from wabeely.export_multi import run_export_multi   # decision 65: all targets into one content.db
        return run_export_multi(cfg)
    conn = db.connect(cfg.path("pipeline_db"))
    out_path = Path(cfg.path("content_db"))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    reg_path = Path(cfg.raw["paths"].get("id_registry", "data/id_registry.tsv"))
    registry = IdRegistry(reg_path if reg_path.is_absolute() else cfg.root / reg_path)
    tmp = out_path.with_suffix(".tmp.db")
    try:
        stats = build_content_db(cfg, conn, tmp, registry)
    finally:
        conn.close()
    if stats["senses"] == 0:
        tmp.unlink(missing_ok=True)
        print("Dışa aktarılacak onaylı anlam yok (önce `run`). content.db yazılmadı.")
        return 2
    if stats["foreign_key_problems"] or stats["integrity"] != "ok":
        print(f"HATA: bütünlük kontrolü geçmedi (fk: {stats['foreign_key_problems']}, integrity: {stats['integrity']}). "
              f"Dosya: {tmp}")
        return 1
    from wabeely.puzzle.stage import apply_frozen_puzzles  # frozen puzzles survive a rebuild

    puzzles = apply_frozen_puzzles(cfg, tmp)
    if puzzles and (puzzles["integrity"] != "ok" or puzzles["fk_problems"]):
        print(f"HATA: bulmacalar yazılınca bütünlük bozuldu ({puzzles}). Dosya: {tmp}")
        return 1
    os.replace(tmp, out_path)
    registry.save()
    summary = out_path.with_name("content_summary.txt")
    write_summary(out_path, summary, stats)
    rel = lambda p: p.relative_to(cfg.root) if p.is_relative_to(cfg.root) else p  # noqa: E731
    print(f"content.db yazıldı: {rel(out_path)}")
    print(f"  kelime {stats['words']}, anlam {stats['senses']}, kavram {stats['concepts']}, örnek {stats['examples']}, "
          f"çeviri {stats['translations']}, ipucu {stats['hints']} (ele veren: {stats['hints_gives_away']})")
    sk = stats["skipped"]
    print(f"  dışarıda kalan anlam: içerik bitmemiş/incelemede {sk['content_not_done']}, eksik metin {sk['missing_text']}, "
          f"content_skip (a/an/the) {sk.get('content_skip', 0)}, seviye dışı {sk.get('level_excluded', 0)}")
    if stats["cloze_missing"]:
        print(f"  UYARI: {len(stats['cloze_missing'])} anlam için boşluklu cümle üretilemedi")
    print(f"  bütünlük: integrity={stats['integrity']}, foreign_key_check={stats['foreign_key_problems']} sorun")
    print(f"  yeni ID: {registry.new} (kayıt: {rel(registry.path)})")
    print(f"  özet: {rel(summary)}")
    if puzzles is None:
        print("  Not: bulmaca yok (önce `python -m wabeely puzzles`). curricula tabloları boş.")
    else:
        print(f"  bulmaca: {puzzles['written']} (data/puzzles'tan), atlanan {len(puzzles['skipped'])}")
    return 0
