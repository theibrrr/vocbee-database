"""`python -m wabeely puzzles`: build (or reuse) the frozen puzzle set and write it into dist/content.db."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from wabeely.config import Config
from wabeely.puzzle.generate import apply_puzzles, generate, load_frozen, rules_by_level, save_frozen


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def frozen_path(cfg: Config, lang: str) -> Path:
    """data/puzzles/<lang>.json (config paths.puzzles_dir can point elsewhere, e.g. for a dry run)."""
    d = cfg.raw.get("paths", {}).get("puzzles_dir") or "data/puzzles"
    d = Path(d) if Path(d).is_absolute() else cfg.root / d
    return d / f"{lang}.json"


def blocklist_for(cfg: Config, lang: str) -> set[str]:
    rel = cfg.raw.get("puzzle", {}).get("blocklist", f"languages/{lang}_game_blocklist.txt")
    path = cfg.root / rel.format(lang=lang)
    if not path.exists():
        return set()
    return {line.strip().lower() for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.startswith("#")}


def apply_frozen_puzzles(cfg: Config, content_db: Path, built_at: str | None = None) -> dict | None:
    """Copies data/puzzles/<lang>.json into a content.db (used by `export` and `puzzles`).
    Returns None when no frozen puzzle file exists."""
    lang = cfg.target_lang
    path = frozen_path(cfg, lang)
    if not path.exists():
        return None
    data = load_frozen(path)
    con = sqlite3.connect(content_db)
    try:
        con.execute("PRAGMA foreign_keys = ON")
        result = apply_puzzles(con, lang, data["puzzles"])
        counts_row = con.execute("SELECT value FROM meta WHERE key = 'counts'").fetchone()
        counts = json.loads(counts_row[0]) if counts_row else {}
        counts["puzzles"] = con.execute("SELECT count(*) FROM puzzles").fetchone()[0]
        meta = {
            "counts": json.dumps(counts, ensure_ascii=False),
            "content_version": str(cfg.raw.get("export", {}).get("content_version", "dev")),
            "puzzles_generated_at": data.get("generated_at", ""),
        }
        if built_at:
            meta["built_at"] = built_at
        con.executemany("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", meta.items())
        con.commit()
        result["fk_problems"] = len(con.execute("PRAGMA foreign_key_check").fetchall())
        result["integrity"] = con.execute("PRAGMA integrity_check").fetchone()[0]
    finally:
        con.close()
    return result


def run_puzzles(cfg: Config, force: bool = False) -> int:
    content_db = Path(cfg.path("content_db"))
    if not content_db.exists():
        print(f"{content_db} yok. Önce: python -m wabeely export")
        return 2
    lang = cfg.target_lang
    levels = list(cfg.raw.get("export", {}).get("levels", ["A1", "A2", "B1", "B2"]))
    path = frozen_path(cfg, lang)
    if path.exists() and not force:
        print(f"Dondurulmuş bulmacalar kullanılıyor: {path.relative_to(cfg.root)} "
              f"(yeniden üretmek için --force; ID'ler değişir, uygulamadaki ilerleme eşleşmez)")
    else:
        rules = rules_by_level(cfg.raw.get("puzzle", {}), levels)
        print(f"Bulmaca üretimi ({lang}, {', '.join(levels)}) — API yok, birkaç dakika sürebilir")
        src = sqlite3.connect(f"file:{content_db.as_posix()}?mode=ro", uri=True)
        try:
            puzzles, stats = generate(src, lang, levels, rules, blocklist_for(cfg, lang))
        finally:
            src.close()
        save_frozen(path, lang, puzzles, stats, rules, _now())
        print(f"  {len(puzzles)} bulmaca → {path.relative_to(cfg.root)}")
    result = apply_frozen_puzzles(cfg, content_db, built_at=_now())
    print(f"content.db'ye yazıldı: {result['written']} bulmaca, atlanan {len(result['skipped'])} "
          f"(integrity={result['integrity']}, foreign_key_check={result['fk_problems']} sorun)")
    if result["skipped"]:
        print(f"  Atlanan (anlamı artık aktif değil ya da play_form değişti): {result['skipped'][:20]}")
    if result["integrity"] != "ok" or result["fk_problems"]:
        return 1
    print("Sonra: python tools/publish_to_app.py")
    return 0


# ---------------------------------------------------------------- decision 65: several target languages
LEVEL_ORDER = ["A1", "A2", "B1", "B2", "C1"]


def apply_frozen_puzzles_multi(cfg: Config, content_db: Path, langs: list[str]) -> dict:
    """Copies data/puzzles/<lang>.json of every target into a multi-target content.db."""
    results = {}
    con = sqlite3.connect(content_db)
    try:
        con.execute("PRAGMA foreign_keys = ON")
        for lang in langs:
            path = frozen_path(cfg, lang)
            if path.exists():
                results[lang] = apply_puzzles(con, lang, load_frozen(path)["puzzles"])
        counts_row = con.execute("SELECT value FROM meta WHERE key = 'counts'").fetchone()
        counts = json.loads(counts_row[0]) if counts_row else {}
        counts["puzzles"] = con.execute("SELECT count(*) FROM puzzles").fetchone()[0]
        con.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('counts', ?)", (json.dumps(counts),))
        con.commit()
        fk = len(con.execute("PRAGMA foreign_key_check").fetchall())
        ic = con.execute("PRAGMA integrity_check").fetchone()[0]
    finally:
        con.close()
    for r in results.values():
        r["fk_problems"], r["integrity"] = fk, ic
    return results


def run_puzzles_multi(cfg: Config, force: bool = False, only_langs: list[str] | None = None) -> int:
    """Every target of the multi-target content.db. A language with a frozen file keeps it and gets only the
    levels it does not cover yet, appended with new ids (English: C1 after the frozen A1–B2).
    only_langs (decision 70): build only these languages (`--force --lang de` rebuilds German and keeps the
    frozen English/Turkish puzzles and their ids); every language's frozen file is still copied into content.db."""
    content_db = Path(cfg.path("content_db"))
    if not content_db.exists():
        print(f"{content_db} yok. Önce: python -m wabeely export")
        return 2
    src = sqlite3.connect(f"file:{content_db.as_posix()}?mode=ro", uri=True)
    meta = dict(src.execute("SELECT key, value FROM meta").fetchall())
    langs = json.loads(meta.get("target_langs") or "[]")
    pairs = json.loads(meta.get("pairs") or "[]")
    try:
        for lang in langs:
            if only_langs and lang not in only_langs:
                continue
            natives = sorted({p["native"] for p in pairs if p["target"] == lang})
            have = [r[0] for r in src.execute(
                "SELECT DISTINCT s.cefr FROM senses s JOIN words w USING(word_id) WHERE w.lang=?", (lang,))]
            levels = [lv for lv in LEVEL_ORDER if lv in have]
            rules = rules_by_level(cfg.raw.get("puzzle", {}), levels)
            path = frozen_path(cfg, lang)
            frozen = load_frozen(path) if path.exists() and not force else None
            covered = {p["cefr"] for p in frozen["puzzles"]} if frozen else set()
            todo = [lv for lv in levels if lv not in covered]
            if not todo:
                print(f"[{lang}] dondurulmuş bulmacalar tam ({len(frozen['puzzles'])}); yeni seviye yok")
                continue
            print(f"[{lang}] bulmaca üretimi: {', '.join(todo)} (ana diller {', '.join(natives)}) — API yok")
            puzzles, stats = generate(src, lang, levels, rules, blocklist_for(cfg, lang), natives=natives, only=todo)
            if frozen:
                ids = {p["puzzle_id"] for p in frozen["puzzles"]}
                clash = [p["puzzle_id"] for p in puzzles if p["puzzle_id"] in ids]
                if clash:
                    print(f"HATA [{lang}]: yeni bulmaca ID'leri dondurulmuş ID'lerle çakışıyor: {clash[:5]}")
                    return 1
                puzzles = frozen["puzzles"] + puzzles
                stats = {**frozen.get("stats", {}), **stats}
            save_frozen(path, lang, puzzles, stats, {lv: rules[lv] for lv in todo}, _now())
            print(f"  [{lang}] {len(puzzles)} bulmaca → {path.relative_to(cfg.root)}")
    finally:
        src.close()
    results = apply_frozen_puzzles_multi(cfg, content_db, langs)
    bad = False
    for lang, r in results.items():
        print(f"content.db [{lang}]: {r['written']} bulmaca, atlanan {len(r['skipped'])}")
        bad |= r["integrity"] != "ok" or bool(r["fk_problems"])
    return 1 if bad else 0
