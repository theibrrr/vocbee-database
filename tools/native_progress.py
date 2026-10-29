"""Progress of a native definition + example run (decision 95). Free: reads build/azure_review.db and the run logs.

    python tools/native_progress.py                    # native_work/full, once
    python tools/native_progress.py --watch 60         # refresh every 60 s (Ctrl+C to stop)
    python tools/native_progress.py native_work/pilot

Per model: calls answered (first round / retry / second opinion), errors, cost, tokens, the pace over the last
10 minutes and the time left for the first round; from the logs: flex waits ("no capacity") and the last lines.
The database is opened read-only and closed after each refresh, so the running job is never blocked
(2026-10-27: a long-lived reader stopped the FR run with "database is locked").
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "build" / "azure_review.db"


def snapshot(work: Path) -> str:
    total = len(list((work / "batches").glob("batch_*.txt")))
    name = work.name
    c = sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True, timeout=5)
    try:
        rows = c.execute(
            """SELECT model, effort,
                      sum(ok=1 AND batch LIKE 'batch_%'), sum(ok=1 AND batch LIKE 'retry_%'),
                      sum(ok=1 AND batch LIKE 'second_%'), sum(ok=0), coalesce(sum(cost_usd), 0),
                      coalesce(sum(input_tokens), 0), coalesce(sum(cached_tokens), 0), coalesce(sum(output_tokens), 0),
                      min(created_at), max(created_at)
               FROM calls WHERE work LIKE ? GROUP BY model, effort ORDER BY min(created_at)""",
            (f"%{name}",)).fetchall()
        since = (datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat(timespec="seconds")
        pace = dict(c.execute("SELECT model, count(*) FROM calls WHERE work LIKE ? AND ok=1 AND created_at >= ? "
                              "GROUP BY model", (f"%{name}", since)).fetchall())
    finally:
        c.close()
    now = datetime.now().strftime("%H:%M:%S")
    out = [f"[{now}] {work} — {total} parti"]
    if not rows:
        out.append("  henüz çağrı yok")
    for model, effort, first, retry, second, err, cost, inp, cached, outp, t0, t1 in rows:
        first, retry, second, err = first or 0, retry or 0, second or 0, err or 0
        line = f"  {model} {effort}: "
        if first:
            line += f"1. tur {first}/{total} (%{100 * first / max(total, 1):.1f})"
        if retry:
            line += f", tekrar {retry}"
        if second:
            line += f", ikinci görüş {second}"
        line += f", hata {err} | ${cost:.3f} | girdi {inp:,} (önbellek {cached:,}) çıktı {outp:,}"
        out.append(line)
        per10 = pace.get(model, 0)
        if first and first < total:
            if per10:
                left = (total - first) / per10 * 10
                out.append(f"    son 10 dk: {per10} çağrı → 1. tur için ~{left / 60:.1f} saat; "
                           f"tahmini 1. tur maliyeti ~${cost / first * total:.2f}")
            else:
                out.append("    son 10 dk: çağrı yok (flex bekliyor olabilir)")
    for log in sorted(work.glob("run_*.log")):
        lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
        waits = sum("flex bekleniyor" in x or "no_capacity" in x for x in lines)
        tail = [x for x in lines if x.strip()][-2:]
        out.append(f"  {log.name}: {len(lines)} satır, flex beklemesi {waits}")
        out += [f"    {x[:150]}" for x in tail]
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("work", nargs="?", default="native_work/full")
    ap.add_argument("--watch", type=int, metavar="SN", help="her SN saniyede yenile")
    a = ap.parse_args()
    work = Path(a.work) if Path(a.work).is_absolute() else ROOT / a.work
    if not (work / "batches").exists():
        print(f"{work} bulunamadı")
        return 2
    while True:
        try:
            print(snapshot(work), flush=True)
        except sqlite3.OperationalError as e:      # the job is writing right now: try again next time
            print(f"okunamadı ({e}); sonra tekrar denenecek", flush=True)
        if not a.watch:
            return 0
        time.sleep(a.watch)
        print()


if __name__ == "__main__":
    sys.exit(main())
