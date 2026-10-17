"""`python -m vocbee puzzles`: build (or reuse) the frozen puzzle set and write it into dist/content.db."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from vocbee.config import Config
from vocbee.puzzle.generate import Rules, apply_puzzles, generate, load_frozen, save_frozen


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def frozen_path(cfg: Config, lang: str) -> Path:
    return cfg.root / "data" / "puzzles" / f"{lang}.json"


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
        print(f"{content_db} yok. Önce: python -m vocbee export")
        return 2
    lang = cfg.target_lang
    levels = list(cfg.raw.get("export", {}).get("levels", ["A1", "A2", "B1", "B2"]))
    path = frozen_path(cfg, lang)
    if path.exists() and not force:
        print(f"Dondurulmuş bulmacalar kullanılıyor: {path.relative_to(cfg.root)} "
              f"(yeniden üretmek için --force; ID'ler değişir, uygulamadaki ilerleme eşleşmez)")
    else:
        rules = Rules.from_config(cfg.raw.get("puzzle", {}))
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
