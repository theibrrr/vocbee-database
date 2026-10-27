"""Builds the development content DB: the full content.db plus mini samples for every other language pair.

    python tools/add_dev_samples.py                         # dist/content.db + samples → dist/content_dev.db
    python tools/add_dev_samples.py --base X --samples Y --out Z

Samples come from the first dev fixture (content_dev_v1.db: 38 hand-written A1 concepts per language,
translations for all 20 pairs). Only pairs WITHOUT real data in the base get samples:
  * targets missing from the base (de, es, fr): their sample words, senses, texts, hints and puzzles are copied;
  * targets with real data (en, tr): the samples' translations into the missing natives (de, es, fr) are added
    to the matching real senses (en: same sense_id; tr: same lemma + same English primary translation), and a
    few mini puzzles are built only from those translated senses.
meta.sample = {"pairs": [[target, native], …], "puzzle_ids": […]} tells the app which pairs are samples and
that sample puzzles are never shown for full pairs. Base data is never changed (rows are only added).
"""
from __future__ import annotations

import argparse
import json
import random
import shutil
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from wabeely.puzzle.generate import ACROSS, DOWN, FUNCTION_POS, Grid, quality, signature, spellable  # noqa: E402

SAMPLE_PUZZLE_BASE = 9_100_000   # mini puzzles built here: 9 100 001 … (v1 copies keep 9 000 00x)
MIN_GRID_WORDS = 2


def table_cols(con, table):
    return [r[1] for r in con.execute(f"PRAGMA table_info({table})")]


def copy_rows(src, dst, table, where, args, remap=None):
    cols = table_cols(src, table)
    rows = src.execute(f"SELECT {','.join(cols)} FROM {table} WHERE {where}", args).fetchall()
    out = []
    for r in rows:
        d = dict(zip(cols, r))
        if remap:
            d = remap(d)
            if d is None:
                continue
        out.append(tuple(d[c] for c in cols))
    dst.executemany(f"INSERT OR IGNORE INTO {table} ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})", out)
    return len(out)


def pairs_with_data(con):
    return {(t, n) for t, n in con.execute(
        "SELECT DISTINCT w.lang, t.native_lang FROM translations t JOIN senses s USING(sense_id) JOIN words w USING(word_id)")}


def mini_puzzles(con, lang, sense_ids, next_id, seed=42):
    """Small crosswords (2+ words) from the given senses only."""
    rows = con.execute(
        f"""SELECT s.sense_id, w.play_form, s.pos FROM senses s JOIN words w USING(word_id)
            WHERE s.sense_id IN ({','.join('?' * len(sense_ids))}) AND w.play_form IS NOT NULL
              AND s.status = 'active' AND length(w.play_form) BETWEEN 3 AND 7""", list(sense_ids)).fetchall()
    sense_of = {}
    for sid, pf, pos in sorted(rows):
        if pos not in FUNCTION_POS:
            sense_of.setdefault(pf, sid)
    idx = {}
    for pf in sense_of:
        idx.setdefault(signature(pf), []).append(pf)
    used, puzzles = set(), []
    rng = random.Random(f"{seed}:{lang}:samples")
    for seed_word in sorted(sense_of, key=lambda w: (-len(w), w)):
        if seed_word in used:
            continue
        cands = [w for w in spellable(signature(seed_word), idx, 3) if w != seed_word and w not in used]
        if not cands:
            continue
        best = None
        for _ in range(20):
            g = Grid(9)
            g.place(seed_word, 0, 0, ACROSS)
            for w in sorted(cands, key=lambda w: (-len(w), rng.random())):
                pos = g.best_position(w, rng)
                if pos:
                    g.place(w, *pos)
            if len(g.words) >= MIN_GRID_WORDS and (best is None or len(g.words) > len(best.words)):
                best = g
        if best is None:
            continue
        q, rows_n, cols_n = quality(best, max(len(best.words), 4))
        r0, _, c0, _ = best.bbox()
        wheel = list(signature(seed_word))
        rng.shuffle(wheel)
        puzzles.append({
            "puzzle_id": next_id + len(puzzles), "lang": lang, "wheel": "".join(wheel), "rows": rows_n, "cols": cols_n,
            "quality": q,
            "words": [(sense_of[w], w, r - r0, c - c0, d) for w, r, c, d in best.words],
        })
        used.update(w for w, *_ in best.words)
    return puzzles


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=str(ROOT / "dist" / "content.db"))
    ap.add_argument("--samples", default=str(ROOT.parent / "vocbee-app" / "assets" / "db" / "content_dev_v1.db"))
    ap.add_argument("--out", default=str(ROOT / "dist" / "content_dev.db"))
    a = ap.parse_args()
    base, samples, out = Path(a.base), Path(a.samples), Path(a.out)
    tmp = out.with_suffix(".tmp.db")
    shutil.copyfile(base, tmp)
    src = sqlite3.connect(f"file:{samples.as_posix()}?mode=ro", uri=True)
    dst = sqlite3.connect(tmp)
    dst.execute("PRAGMA foreign_keys = ON")
    log = []

    base_pairs = pairs_with_data(dst)
    base_targets = {t for (t,) in dst.execute("SELECT DISTINCT lang FROM words")}
    # languages + attributions
    copy_rows(src, dst, "languages", "1=1", [])
    dst.execute("UPDATE languages SET is_target = 1, is_native = 1")
    copy_rows(src, dst, "attributions", "1=1", [])

    # concepts: reuse by key, else new ids after the base's max
    next_concept = dst.execute("SELECT max(concept_id) FROM concepts").fetchone()[0] + 1
    concept_map = {}
    for cid, key, gloss, ili in src.execute("SELECT concept_id, concept_key, gloss_en, ili FROM concepts"):
        row = dst.execute("SELECT concept_id FROM concepts WHERE concept_key = ?", (key,)).fetchone()
        concept_map[cid] = row[0] if row else None
        if row is None:
            concept_map[cid] = next_concept
            dst.execute("INSERT INTO concepts (concept_id, concept_key, gloss_en, ili) VALUES (?,?,?,?)",
                        (next_concept, key, gloss, ili))
            next_concept += 1

    # 1) targets the base does not have: copy everything
    sample_targets = [t for (t,) in src.execute("SELECT DISTINCT lang FROM words ORDER BY 1") if t not in base_targets]
    next_example = dst.execute("SELECT max(example_id) FROM examples").fetchone()[0] + 1
    puzzle_ids: list[int] = []
    for lang in sample_targets:
        wids = [w for (w,) in src.execute("SELECT word_id FROM words WHERE lang = ?", (lang,))]
        sids = [s for (s,) in src.execute(
            f"SELECT sense_id FROM senses WHERE word_id IN ({','.join('?' * len(wids))})", wids)]
        clash = dst.execute(f"SELECT count(*) FROM words WHERE word_id IN ({','.join('?' * len(wids))})", wids).fetchone()[0]
        if clash:
            sys.exit(f"word_id çakışması ({lang}): {clash}")
        marks_w, marks_s = ",".join("?" * len(wids)), ",".join("?" * len(sids))
        copy_rows(src, dst, "words", f"word_id IN ({marks_w})", wids)
        copy_rows(src, dst, "senses", f"sense_id IN ({marks_s})", sids,
                  remap=lambda d: {**d, "concept_id": concept_map[d["concept_id"]]})
        for table in ("definitions", "translations", "hints"):
            copy_rows(src, dst, table, f"sense_id IN ({marks_s})", sids)

        def new_example(d):
            nonlocal next_example
            d = {**d, "example_id": next_example}
            next_example += 1
            return d
        copy_rows(src, dst, "examples", f"sense_id IN ({marks_s})", sids, remap=new_example)
        pids = [p for (p,) in src.execute("SELECT puzzle_id FROM puzzles WHERE lang = ?", (lang,))]
        if pids:
            marks_p = ",".join("?" * len(pids))
            copy_rows(src, dst, "puzzles", f"puzzle_id IN ({marks_p})", pids)
            copy_rows(src, dst, "puzzle_words", f"puzzle_id IN ({marks_p})", pids)
            copy_rows(src, dst, "puzzle_bonus_words", f"puzzle_id IN ({marks_p})", pids)
            puzzle_ids += pids
        log.append(f"{lang}: {len(wids)} kelime, {len(sids)} anlam, {len(pids)} bulmaca kopyalandı")

    # 2) targets the base has: add the missing natives' translations to matching real senses
    next_puzzle = SAMPLE_PUZZLE_BASE + 1
    for lang in sorted(base_targets):
        missing = sorted({n for (_, n) in pairs_with_data(src) if _ == lang} - {n for (t, n) in base_pairs if t == lang} - {lang})
        if not missing:
            continue
        mapped = {}
        for sid, lemma in src.execute(
                "SELECT s.sense_id, w.lemma FROM senses s JOIN words w USING(word_id) WHERE w.lang = ?", (lang,)):
            if not src.execute(f"SELECT 1 FROM translations WHERE sense_id = ? AND native_lang IN ({','.join('?' * len(missing))})",
                               [sid, *missing]).fetchone():
                continue
            if dst.execute("SELECT 1 FROM senses s JOIN words w USING(word_id) WHERE s.sense_id = ? AND w.lang = ? AND w.lemma = ?",
                           (sid, lang, lemma)).fetchone():
                mapped[sid] = sid          # same permanent id (English)
                continue
            en = src.execute("SELECT text FROM translations WHERE sense_id = ? AND native_lang = 'en' AND rank = 1", (sid,)).fetchone()
            cands = dst.execute(
                """SELECT s.sense_id FROM senses s JOIN words w USING(word_id)
                   WHERE w.lang = ? AND w.lemma = ? AND s.status = 'active'
                   ORDER BY (SELECT text FROM translations t WHERE t.sense_id = s.sense_id AND t.native_lang = 'en' AND t.rank = 1) = ? DESC,
                            s.cefr, COALESCE(s.commonness, 99)""",
                (lang, lemma, en[0] if en else "")).fetchall()
            if cands:
                mapped[sid] = cands[0][0]
        added = 0
        for old, new in mapped.items():
            for native, rank, text in src.execute(
                    f"SELECT native_lang, rank, text FROM translations WHERE sense_id = ? AND native_lang IN ({','.join('?' * len(missing))})",
                    [old, *missing]):
                dst.execute("INSERT OR IGNORE INTO translations (sense_id, native_lang, rank, text) VALUES (?,?,?,?)",
                            (new, native, rank, text))
                added += 1
            for native, text, gives in src.execute(
                    f"SELECT lang, text, gives_away FROM hints WHERE sense_id = ? AND hint_type = 'translation' AND lang IN ({','.join('?' * len(missing))})",
                    [old, *missing]):
                dst.execute("INSERT OR IGNORE INTO hints (sense_id, hint_type, lang, text, gives_away) VALUES (?, 'translation', ?, ?, ?)",
                            (new, native, text, gives))
        puzzles = mini_puzzles(dst, lang, set(mapped.values()), next_puzzle)
        cefr_of = dict(dst.execute(f"SELECT sense_id, cefr FROM senses WHERE sense_id IN ({','.join('?' * len(mapped))})",
                                   list(mapped.values())).fetchall())
        for p in puzzles:
            level = min(cefr_of[sid] for sid, *_ in p["words"])
            dst.execute("INSERT INTO puzzles (puzzle_id, lang, cefr, wheel, rows, cols, quality) VALUES (?,?,?,?,?,?,?)",
                        (p["puzzle_id"], lang, level, p["wheel"], p["rows"], p["cols"], p["quality"]))
            dst.executemany(
                "INSERT INTO puzzle_words (puzzle_id, sense_id, answer, row, col, direction, level_role) VALUES (?,?,?,?,?,?,?)",
                [(p["puzzle_id"], sid, a, r, c, d, "target" if cefr_of[sid] == level else "upper") for sid, a, r, c, d in p["words"]])
            puzzle_ids.append(p["puzzle_id"])
        next_puzzle += len(puzzles)
        log.append(f"{lang}: {len(mapped)} gerçek anlama {', '.join(missing)} çevirisi ({added} satır), "
                   f"{len(puzzles)} mini bulmaca: " + "; ".join("/".join(w for _, w, *_ in p["words"]) for p in puzzles))

    # meta
    langs = [c for (c,) in dst.execute("SELECT code FROM languages ORDER BY rowid")]
    all_pairs = pairs_with_data(dst)
    sample_pairs = sorted(p for p in all_pairs if p not in base_pairs and p[0] != p[1])
    pairs_meta = []
    for t, n in sorted(all_pairs):
        if t == n:
            continue
        levels = [lv for (lv,) in dst.execute(
            """SELECT DISTINCT s.cefr FROM senses s JOIN words w USING(word_id)
               WHERE w.lang = ? AND s.status = 'active' AND EXISTS (SELECT 1 FROM translations t WHERE t.sense_id = s.sense_id AND t.native_lang = ?)
               ORDER BY 1""", (t, n))]
        pairs_meta.append({"target": t, "native": n, "levels": levels, "sample": (t, n) in sample_pairs})
    base_version = dst.execute("SELECT value FROM meta WHERE key = 'content_version'").fetchone()[0]
    counts = {t: dst.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
              for t in ("words", "senses", "concepts", "examples", "translations", "hints", "puzzles")}
    meta = {
        "content_version": f"{base_version}+samples",
        "dev": "true",
        "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "native_langs": json.dumps(langs),
        "target_langs": json.dumps(langs),
        "pairs": json.dumps(pairs_meta),
        "sample": json.dumps({"pairs": [list(p) for p in sample_pairs], "puzzle_ids": sorted(puzzle_ids)}),
        "counts": json.dumps(counts),
    }
    dst.executemany("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", meta.items())
    dst.commit()
    fk = dst.execute("PRAGMA foreign_key_check").fetchall()
    ic = dst.execute("PRAGMA integrity_check").fetchone()[0]
    dst.close()
    src.close()
    if fk or ic != "ok":
        sys.exit(f"HATA: bütünlük (integrity={ic}, fk={len(fk)}). Dosya: {tmp}")
    tmp.replace(out)
    print("\n".join(log))
    print(f"örnek çift: {len(sample_pairs)}, tam çift: {len([p for p in base_pairs if p[0] != p[1]])}, "
          f"örnek bulmaca: {len(puzzle_ids)} → {out}")
    print(f"sürüm: {meta['content_version']}  (sonra: python tools/publish_to_app.py --dev)")


if __name__ == "__main__":
    main()
