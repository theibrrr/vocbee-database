"""Shared helpers for AI stages."""

from __future__ import annotations

import json
import sqlite3
import threading
from dataclasses import dataclass
from datetime import datetime, timezone

from wabeely.config import Config
from wabeely.lang import LanguageProfile, load_language
from wabeely.llm import LLMGateway


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class StageContext:
    cfg: Config
    conn: sqlite3.Connection
    lock: threading.Lock
    llm: LLMGateway
    target: LanguageProfile

    @classmethod
    def create(cls, cfg: Config, conn: sqlite3.Connection, llm: LLMGateway, lock: threading.Lock) -> "StageContext":
        return cls(cfg, conn, lock, llm, load_language(cfg.target_lang, cfg.path("languages_dir")))

    # roles -------------------------------------------------------------
    @property
    def pair(self) -> tuple[str, str]:
        a, b = self.cfg.raw.get("pair", ["deepseek", "openai"])
        return a, b

    @property
    def merge_role(self) -> str:
        return self.cfg.raw.get("merge_role", "openai")

    # db helpers (callers hold no lock) ----------------------------------
    def q(self, sql: str, args=()) -> list[sqlite3.Row]:
        with self.lock:
            return self.conn.execute(sql, args).fetchall()

    def set_status(self, entity: str, entity_id: int, stage: str, status: str, error: str | None = None,
                   conn: sqlite3.Connection | None = None) -> None:
        sql = """INSERT INTO stage_status(entity, entity_id, stage, status, error, updated_at) VALUES (?,?,?,?,?,?)
                 ON CONFLICT(entity, entity_id, stage) DO UPDATE SET status=excluded.status,
                   error=excluded.error, updated_at=excluded.updated_at"""
        args = (entity, entity_id, stage, status, error, now())
        if conn is not None:
            conn.execute(sql, args)
        else:
            with self.lock:
                self.conn.execute(sql, args)
                self.conn.commit()


def record_comparison(conn: sqlite3.Connection, stage: str, entity: str, entity_id: int, agreed: bool,
                      detail=None) -> None:
    conn.execute(
        "INSERT OR REPLACE INTO comparisons(stage, entity, entity_id, agreed, detail) VALUES (?,?,?,?,?)",
        (stage, entity, entity_id, int(bool(agreed)), json.dumps(detail, ensure_ascii=False) if detail is not None else None),
    )


def add_review(conn: sqlite3.Connection, kind: str, entity: str, entity_id: int, payload: dict,
               reason: str, lang: str | None = None) -> None:
    conn.execute(
        """INSERT INTO review_queue(kind, entity, entity_id, lang, payload, reason, status, created_at)
           VALUES (?,?,?,?,?,?, 'open', ?)
           ON CONFLICT(kind, entity, entity_id, lang) DO UPDATE SET payload=excluded.payload,
             reason=excluded.reason, status='open', resolution=NULL""",
        (kind, entity, entity_id, lang or "", json.dumps(payload, ensure_ascii=False), reason, now()),
    )


def lang_name(code: str) -> str:
    """English name of a language, from languages/<code>.yaml (used inside prompts)."""
    return load_language(code).name_en
