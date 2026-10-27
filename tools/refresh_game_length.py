"""Karar 70: limits.word_max_len büyüyünce (7 → 9) pipeline DB'sini API'siz günceller.

Aşama 2c, çarka sığmayan kelimelerin anlamlarını oyuna uygun değil (game_eligible=0) diye kaydediyordu; modellerin
kendi oyu (aile dostu mu, özel isim mi) sense_candidates.vote_a / vote_b / arbiter içinde duruyor. Bu araç:
  1. words.game_length_ok'u yeni sınıra göre yeniden hesaplar (ingest ile aynı fits_wheel);
  2. sığmazken sığar hale gelen kelimelerin anlamlarına modellerin oyunu geri yazar: hakem kararıysa hakemin oyu,
     anlaşmaysa iki modelin ortak oyu (aşama 2c ile aynı: ikisi de evet derse evet). Claude kuyruğundan geçmiş
     (decided_by = review) anlamlara dokunmaz.
Sonra Claude düzeltmeleri yeniden uygulanmalı (game_eligible düzeltmeleri modellerin oyunu ezer):
  python -m wabeely --target <dil> apply-fixes <reports/claude_fixes_<dil>.jsonl ...>

Kullanım (repo kökünden): python tools/refresh_game_length.py --target de [--dry-run]
"""
import argparse
import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from wabeely.config import load_config  # noqa: E402
from wabeely.ingest import fits_wheel  # noqa: E402
from wabeely.lang import load_language  # noqa: E402


def model_vote(decided_by: str, vote_a: str | None, vote_b: str | None, arbiter: str | None) -> bool | None:
    """The 2c decision on game_eligible before the length rule zeroed it; None = not the models' call."""
    if decided_by == "arbiter" and arbiter:
        return bool(json.loads(arbiter).get("game_eligible"))
    if decided_by == "agreement" and vote_a and vote_b:
        return bool(json.loads(vote_a).get("game_eligible") and json.loads(vote_b).get("game_eligible"))
    return None


def refresh(conn: sqlite3.Connection, lang_code: str, cfg, dry_run: bool = False) -> Counter:
    lang = load_language(lang_code)
    st: Counter = Counter()
    opened: list[int] = []
    for wid, lemma, pos_list, old in conn.execute(
            "SELECT word_id, lemma, pos_list, game_length_ok FROM words WHERE lang = ?", (lang_code,)).fetchall():
        pos = {p["pos"] for p in json.loads(pos_list or "[]")}
        new = int(fits_wheel(lang, lemma, pos, cfg))
        if new == old:
            continue
        st["words_now_fit" if new else "words_no_longer_fit"] += 1
        if not dry_run:
            conn.execute("UPDATE words SET game_length_ok = ? WHERE word_id = ?", (new, wid))
        if new:
            opened.append(wid)
    for lid, lemma, pos, old in conn.execute(
            "SELECT lexeme_id, lemma, pos, game_length_ok FROM lexemes WHERE lang = ?", (lang_code,)).fetchall():
        new = int(fits_wheel(lang, lemma, {pos}, cfg))
        if new != old and not dry_run:
            conn.execute("UPDATE lexemes SET game_length_ok = ? WHERE lexeme_id = ?", (new, lid))
    for wid in opened:
        for sid, cid, ge, decided_by, va, vb, arb in conn.execute(
                """SELECT s.sense_id, s.candidate_id, s.game_eligible, c.decided_by, c.vote_a, c.vote_b, c.arbiter
                   FROM senses s LEFT JOIN sense_candidates c USING(candidate_id) WHERE s.word_id = ?""", (wid,)).fetchall():
            vote = model_vote(decided_by or "", va, vb, arb)
            if vote is None:
                st["senses_kept_not_model_decision"] += 1
                continue
            st["senses_eligible" if vote else "senses_not_eligible_by_vote"] += 1
            if not dry_run and int(vote) != ge:
                conn.execute("UPDATE senses SET game_eligible = ? WHERE sense_id = ?", (int(vote), sid))
                conn.execute("UPDATE sense_candidates SET game_eligible = ? WHERE candidate_id = ?", (int(vote), cid))
    if not dry_run:
        conn.commit()
    return st


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--target", required=True)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    cfg = load_config(ROOT / "config.yaml", root=ROOT, target=args.target)
    db = Path(cfg.path("pipeline_db"))
    conn = sqlite3.connect(db)
    try:
        st = refresh(conn, args.target, cfg, args.dry_run)
    finally:
        conn.close()
    print(f"{db.name} (word_max_len {cfg.word_max_len}{', dry run' if args.dry_run else ''}): {dict(st)}")
    if st["senses_eligible"] and not args.dry_run:
        print(f"Sonra: python -m wabeely --target {args.target} apply-fixes <Claude düzeltme dosyaları>, ardından export")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
