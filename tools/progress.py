"""Progress of running (or finished) pipeline runs — read only, safe while `run` is working. API yok.

    python tools/progress.py                 # all targets once
    python tools/progress.py --watch         # refresh every 30 s (Ctrl+C to stop)
    python tools/progress.py --watch 10 en tr

Per target: words through the sense stage, senses through the content stage, translations missing for the
run's native languages, cost so far (this target's llm_calls), speed over the last 10 minutes and the ETA.
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from wabeely.config import load_config  # noqa: E402

ACTIVE = ("EXISTS (SELECT 1 FROM lexemes l JOIN lexeme_sources ls ON ls.lexeme_id=l.lexeme_id "
          "WHERE l.word_id = w.word_id)")
TERMINAL = "('done','unsuitable','no_senses','review')"


def bar(done: int, total: int, width: int = 30) -> str:
    frac = done / total if total else 1.0
    n = int(round(frac * width))
    return "█" * n + "░" * (width - n) + f" {frac * 100:5.1f}%  {done}/{total}"


def stats(path: Path) -> dict:
    c = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True, timeout=10)
    q = lambda sql, *a: c.execute(sql, a).fetchone()[0]  # noqa: E731
    words = q(f"SELECT COUNT(*) FROM words w WHERE {ACTIVE}")
    w_done = q(f"""SELECT COUNT(*) FROM words w WHERE {ACTIVE} AND EXISTS (SELECT 1 FROM stage_status st
                  WHERE st.entity='word' AND st.entity_id=w.word_id AND st.stage='senses' AND st.status IN {TERMINAL})""")
    senses = q("SELECT COUNT(*) FROM senses")
    s_done = q(f"""SELECT COUNT(*) FROM senses s JOIN stage_status st ON st.entity='sense' AND st.entity_id=s.sense_id
                   AND st.stage='content' WHERE st.status IN ('done','review')""")
    failed = q("SELECT COUNT(*) FROM stage_status WHERE status='failed'")
    cost = q("SELECT COALESCE(SUM(cost_usd), 0) FROM llm_calls")
    since = (datetime.now(timezone.utc) - timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M:%SZ")
    recent_cost = q("SELECT COALESCE(SUM(cost_usd), 0) FROM llm_calls WHERE created_at >= ?", since)
    recent_calls = q("SELECT COUNT(*) FROM llm_calls WHERE created_at >= ?", since)
    last = q("SELECT MAX(created_at) FROM llm_calls")
    # speed: words that finished the sense stage and senses that finished content in the last 10 minutes
    w_recent = q("""SELECT COUNT(*) FROM stage_status WHERE entity='word' AND stage='senses'
                    AND status IN ('done','unsuitable','no_senses','review') AND updated_at >= ?""", since)
    s_recent = q("""SELECT COUNT(*) FROM stage_status WHERE entity='sense' AND stage='content'
                    AND status IN ('done','review') AND updated_at >= ?""", since)
    c.close()
    return dict(words=words, w_done=w_done, senses=senses, s_done=s_done, failed=failed, cost=cost,
                recent_cost=recent_cost, recent_calls=recent_calls, last=last, w_recent=w_recent, s_recent=s_recent)


def eta(left: int, per_10min: int) -> str:
    if left <= 0:
        return "bitti"
    if per_10min <= 0:
        return "?"
    m = left / per_10min * 10
    return f"~{int(m // 60)} sa {int(m % 60)} dk"


def show(targets: list[str]) -> None:
    now = datetime.now(timezone.utc).strftime("%H:%M:%S UTC")
    print(f"\nWabeely çalıştırma durumu — {now}")
    for t in targets:
        cfg = load_config(target=t)
        path = cfg.path("pipeline_db")
        if not path.exists():
            continue
        s = stats(path)
        # senses per finished word so far, to guess how many senses the unfinished words will add
        spw = s["senses"] / s["w_done"] if s["w_done"] else 1.6
        senses_expected = max(s["senses"], int(s["senses"] + (s["words"] - s["w_done"]) * spw))
        active = s["last"] and s["last"] >= (datetime.now(timezone.utc) - timedelta(minutes=3)).strftime("%Y-%m-%dT%H:%M:%SZ")
        state = "ÇALIŞIYOR" if active else "durgun"
        print(f"\n[{t}] {state}   maliyet ${s['cost']:.2f} (son 10 dk ${s['recent_cost']:.3f}, {s['recent_calls']} çağrı)"
              + (f"   başarısız {s['failed']}" if s["failed"] else ""))
        print(f"  anlam aşaması  {bar(s['w_done'], s['words'])}   kalan {eta(s['words'] - s['w_done'], s['w_recent'])}")
        print(f"  içerik+çeviri  {bar(s['s_done'], senses_expected)}   kalan {eta(senses_expected - s['s_done'], s['s_recent'])}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("targets", nargs="*", default=["en", "tr", "de", "es", "fr"])
    ap.add_argument("--watch", nargs="?", const=30, type=int, default=None, help="her N saniyede yenile")
    a = ap.parse_args()
    try:
        while True:
            show(a.targets)
            if a.watch is None:
                return 0
            time.sleep(a.watch)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
