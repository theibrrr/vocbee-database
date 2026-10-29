"""build/pipeline_v2.db — the working database (never shipped to the app).

Schema v3 (2026-10-11, "v2 design"):
  * `words` is the written form (lang + lemma). The sense stage and the game
    work on words; `lexemes` (lemma + pos) stay as source records.
  * a sense belongs to a word and carries its own POS and CEFR.
  * every approved sense points to a language-independent `concepts` row.
A database created with an older schema is refused (use a new file)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

PIPELINE_SCHEMA_VERSION = 4

PIPELINE_SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT
);

-- One row per raw source file that was ingested.
CREATE TABLE IF NOT EXISTS sources (
    source       TEXT PRIMARY KEY,
    lang         TEXT NOT NULL,
    path         TEXT NOT NULL,
    url          TEXT,
    license      TEXT,
    sha256       TEXT,
    downloaded_at TEXT,
    ingested_at  TEXT
);

-- Written forms (lang + lemma). The unit of the sense stage and of the game.
CREATE TABLE IF NOT EXISTS words (
    word_id        INTEGER PRIMARY KEY,
    lang           TEXT NOT NULL,
    lemma          TEXT NOT NULL,
    source_cefr    TEXT,             -- lowest level over its lexemes
    pos_list       TEXT NOT NULL,    -- JSON [{"pos": "noun", "source_cefr": "A1"}, ...]
    game_length_ok INTEGER NOT NULL, -- 1 if the lemma fits the wheel (len + alphabet)
    created_at     TEXT NOT NULL,
    UNIQUE (lang, lemma)
);

-- Candidate lexemes produced by ingest (lemma + pos per language) = source records.
CREATE TABLE IF NOT EXISTS lexemes (
    lexeme_id      INTEGER PRIMARY KEY,
    word_id        INTEGER REFERENCES words(word_id),
    lang           TEXT NOT NULL,
    lemma          TEXT NOT NULL,
    pos            TEXT NOT NULL,
    source_cefr    TEXT,             -- lowest level over all sources
    variants       TEXT,             -- JSON list of other spellings, e.g. ["colour"]
    game_length_ok INTEGER NOT NULL, -- 1 if lemma fits the wheel (len + alphabet)
    created_at     TEXT NOT NULL,
    UNIQUE (lang, lemma, pos)
);

-- Per-source provenance of each lexeme (keeps every source's own CEFR).
CREATE TABLE IF NOT EXISTS lexeme_sources (
    lexeme_id    INTEGER NOT NULL REFERENCES lexemes(lexeme_id),
    source       TEXT NOT NULL,
    raw_headword TEXT NOT NULL,
    raw_pos      TEXT NOT NULL,
    source_cefr  TEXT,
    PRIMARY KEY (lexeme_id, source, raw_headword, raw_pos, source_cefr)
);

-- Everything ingest dropped, with the reason.
CREATE TABLE IF NOT EXISTS ingest_rejections (
    source       TEXT NOT NULL,
    lang         TEXT NOT NULL,
    raw_headword TEXT NOT NULL,
    raw_pos      TEXT,
    raw_cefr     TEXT,
    reason       TEXT NOT NULL,
    detail       TEXT
);
CREATE INDEX IF NOT EXISTS idx_rejections_source ON ingest_rejections(source);

-- Stage status per record, so every stage can resume idempotently.
CREATE TABLE IF NOT EXISTS stage_status (
    entity     TEXT NOT NULL,        -- 'lexeme' | 'sense' | ...
    entity_id  INTEGER NOT NULL,
    stage      TEXT NOT NULL,        -- 'senses' | 'content' | ...
    status     TEXT NOT NULL,        -- 'pending' | 'done' | 'failed' | 'review'
    error      TEXT,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (entity, entity_id, stage)
);

-- ---------------------------------------------------------------- LLM calls
-- Every call (raw request/response, prompt version, tokens, cost). cache_key =
-- sha256(provider + model + prompt_version + input); an 'ok' row is reused
-- instead of paying twice.
CREATE TABLE IF NOT EXISTS llm_calls (
    call_id          INTEGER PRIMARY KEY,
    cache_key        TEXT NOT NULL,
    role             TEXT NOT NULL,      -- config provider key: deepseek | openai | arbiter
    provider         TEXT NOT NULL,
    model            TEXT NOT NULL,
    prompt_name      TEXT NOT NULL,
    prompt_version   TEXT NOT NULL,
    stage            TEXT,
    entity           TEXT,
    entity_id        INTEGER,
    request_json     TEXT NOT NULL,      -- body only; never headers / keys
    response_text    TEXT,
    parsed_json      TEXT,
    input_tokens     INTEGER,
    cached_tokens    INTEGER,
    output_tokens    INTEGER,
    reasoning_tokens INTEGER,
    cost_usd         REAL,
    status           TEXT NOT NULL,      -- ok | error
    error            TEXT,
    attempts         INTEGER,
    latency_ms       INTEGER,
    created_at       TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_llm_cache_ok ON llm_calls(cache_key) WHERE status = 'ok';
CREATE INDEX IF NOT EXISTS idx_llm_entity ON llm_calls(entity, entity_id);

-- One row per `run` invocation (report shows the latest run's cost separately).
CREATE TABLE IF NOT EXISTS runs (
    run_id     INTEGER PRIMARY KEY,
    started_at TEXT NOT NULL,
    limit_n    INTEGER,
    redo       INTEGER NOT NULL DEFAULT 0,
    words      INTEGER
);

-- Pilot / run selection (so re-runs work on the same words).
CREATE TABLE IF NOT EXISTS run_selection (
    run_name  TEXT NOT NULL,
    word_id   INTEGER NOT NULL REFERENCES words(word_id),
    stratum   TEXT,
    PRIMARY KEY (run_name, word_id)
);

-- ---------------------------------------------------------------- stage 2
-- Merged candidate senses with both votes and the decision.
CREATE TABLE IF NOT EXISTS sense_candidates (
    candidate_id  INTEGER PRIMARY KEY,
    word_id       INTEGER NOT NULL REFERENCES words(word_id),
    sense_key     TEXT NOT NULL,
    pos           TEXT NOT NULL,
    gloss         TEXT NOT NULL,
    origin        TEXT NOT NULL,         -- both | a_only | b_only | merge_call
    vote_a        TEXT,                  -- JSON
    vote_b        TEXT,                  -- JSON
    arbiter       TEXT,                  -- JSON
    keep          INTEGER,
    cefr          TEXT,
    cefr_disputed INTEGER DEFAULT 0,
    game_eligible INTEGER,
    commonness    REAL,                  -- mean rank from votes (1 = most common)
    decided_by    TEXT,                  -- agreement | arbiter | review | rule
    status        TEXT NOT NULL,         -- approved | dropped | review | merged
    fingerprint   TEXT,                  -- JSON {"tr": [...], "de": [...], "es": [...]} (schema v4)
    merged_into   TEXT,                  -- sense_key of the candidate this one was merged into
    UNIQUE (word_id, sense_key)
);

-- Language-independent meanings. v1 (one target language): one concept per
-- approved sense. A later target language links its senses to these.
CREATE TABLE IF NOT EXISTS concepts (
    concept_id   INTEGER PRIMARY KEY,
    concept_key  TEXT NOT NULL UNIQUE,   -- e.g. "bank.money_institution"
    gloss_en     TEXT NOT NULL,
    ili          TEXT,                   -- optional link to the CILI concept index
    created_at   TEXT NOT NULL
);

-- Approved senses (source of truth for later stages / export).
CREATE TABLE IF NOT EXISTS senses (
    sense_id       INTEGER PRIMARY KEY,
    word_id        INTEGER NOT NULL REFERENCES words(word_id),
    lexeme_id      INTEGER REFERENCES lexemes(lexeme_id),   -- source record with the same POS, if any
    candidate_id   INTEGER REFERENCES sense_candidates(candidate_id),
    sense_key      TEXT NOT NULL,
    pos            TEXT NOT NULL,
    gloss          TEXT NOT NULL,
    cefr           TEXT NOT NULL,
    cefr_disputed  INTEGER NOT NULL DEFAULT 0,
    game_eligible  INTEGER NOT NULL,
    commonness     REAL,
    frequency_rank INTEGER,
    concept_id     INTEGER REFERENCES concepts(concept_id),
    UNIQUE (word_id, sense_key)
);
CREATE INDEX IF NOT EXISTS idx_senses_word ON senses(word_id);

-- ---------------------------------------------------------------- stage 3
CREATE TABLE IF NOT EXISTS definitions (
    sense_id   INTEGER NOT NULL REFERENCES senses(sense_id),
    lang       TEXT NOT NULL,
    text       TEXT NOT NULL,
    decided_by TEXT,
    PRIMARY KEY (sense_id, lang)
);
CREATE TABLE IF NOT EXISTS examples (
    example_id INTEGER PRIMARY KEY,
    sense_id   INTEGER NOT NULL REFERENCES senses(sense_id),
    lang       TEXT NOT NULL,
    text       TEXT NOT NULL,
    form_used  TEXT,                     -- the form of the word in the sentence (for the cloze hint)
    decided_by TEXT,
    UNIQUE (sense_id, lang, text)
);
CREATE TABLE IF NOT EXISTS translations (
    sense_id   INTEGER NOT NULL REFERENCES senses(sense_id),
    lang       TEXT NOT NULL,
    text       TEXT NOT NULL,
    is_primary INTEGER NOT NULL,
    decided_by TEXT,
    PRIMARY KEY (sense_id, lang, text)
);

-- Decision 90: the native definition + example (definitions / examples rows with lang = <native>) and the
-- fingerprint of the source they were written from (target definition, target example, pos, native equivalents).
CREATE TABLE IF NOT EXISTS native_content (
    sense_id    INTEGER NOT NULL REFERENCES senses(sense_id),
    lang        TEXT NOT NULL,           -- the native language
    src_hash    TEXT NOT NULL,           -- wabeely.native.fingerprint; another value = stale
    flag        TEXT,                    -- grammar | idiom | ambiguous | unverifiable; NULL = none
    flag_reason TEXT,
    decided_by  TEXT,
    updated_at  TEXT NOT NULL,
    PRIMARY KEY (sense_id, lang)
);

-- Per-step comparison results for the report (agreement rates).
CREATE TABLE IF NOT EXISTS comparisons (
    stage      TEXT NOT NULL,            -- senses_propose | senses_keep | senses_cefr | ...
    entity     TEXT NOT NULL,
    entity_id  INTEGER NOT NULL,
    agreed     INTEGER NOT NULL,
    detail     TEXT,
    PRIMARY KEY (stage, entity, entity_id)
);

-- Corrections applied by `apply-fixes` (Claude review of the finished dataset, 2026-10-11).
-- The JSONL file is the durable record; after a --redo, apply it again.
CREATE TABLE IF NOT EXISTS manual_fixes (
    fix_id     INTEGER PRIMARY KEY,
    source     TEXT NOT NULL,            -- e.g. 'claude_review'
    fix_key    TEXT NOT NULL,            -- <lemma>:<sense_key>
    field      TEXT NOT NULL,            -- definition | example | translation | cefr | game_eligible | drop_sense
    old_value  TEXT,
    new_value  TEXT,
    severity   TEXT,
    reason     TEXT,
    status     TEXT NOT NULL,            -- applied | rejected | skipped
    problems   TEXT,
    applied_at TEXT NOT NULL
);

-- Items the arbiter could not settle; exported/imported by `review`.
CREATE TABLE IF NOT EXISTS review_queue (
    review_id  INTEGER PRIMARY KEY,
    kind       TEXT NOT NULL,            -- sense | translation | content
    entity     TEXT NOT NULL,
    entity_id  INTEGER NOT NULL,
    lang       TEXT,
    payload    TEXT NOT NULL,            -- JSON: options, arbiter note
    reason     TEXT,
    status     TEXT NOT NULL DEFAULT 'open',   -- open | resolved
    resolution TEXT,
    created_at TEXT NOT NULL,
    UNIQUE (kind, entity, entity_id, lang)
);
"""


class OldSchemaError(RuntimeError):
    pass


# (table, column, declaration) — added to existing databases on connect (v3 -> v4)
MIGRATIONS = [
    ("sense_candidates", "fingerprint", "TEXT"),
    ("sense_candidates", "merged_into", "TEXT"),
    ("senses", "grammar", "TEXT"),          # decision 62: {"gender": "f"} for de/es/fr nouns (content_generate.v4)
    ("examples", "highlight_start", "INTEGER"),  # decision 63: character span of the word in the sentence
    ("examples", "highlight_end", "INTEGER"),
    ("words", "extra", "TEXT"),             # decision 63: source hints, e.g. {"gender": "f", "freq_rank": 812}
]


def connect(path: str | Path) -> sqlite3.Connection:
    path = Path(path)
    if str(path) != ":memory:":
        path.parent.mkdir(parents=True, exist_ok=True)
    # 2026-10-27: a reader (tools/progress.py --watch) on a 1.4 GB DB held its lock longer than the default 5 s
    # and the FR run stopped with "database is locked"; writers wait up to 120 s instead.
    conn = sqlite3.connect(str(path), check_same_thread=False, timeout=120)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        init_schema(conn, path)
    except OldSchemaError:
        conn.close()
        raise
    return conn


def _columns(conn: sqlite3.Connection, table: str) -> set[str]:
    return {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}


def init_schema(conn: sqlite3.Connection, path: str | Path = "") -> None:
    cols = _columns(conn, "senses")
    if cols and "word_id" not in cols:
        raise OldSchemaError(
            f"{path}: eski şemalı pipeline veritabanı (lexeme bazlı). Bu dosyaya dokunulmadı. "
            "config.yaml → paths.pipeline_db yeni bir dosyayı göstermeli (ör. build/pipeline_v2.db).")
    conn.executescript(PIPELINE_SCHEMA)
    for table, column, decl in MIGRATIONS:   # additive migrations for existing v3 files
        if column not in _columns(conn, table):
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {decl}")
    conn.execute(
        "INSERT OR REPLACE INTO meta(key, value) VALUES ('schema_version', ?)",
        (str(PIPELINE_SCHEMA_VERSION),),
    )
    conn.commit()
