"""Progress of a native definition + example run (decision 95). Free: reads build/azure_review.db and the run logs.

    python tools/native_progress.py                    # one progress bar for native_work/full
    python tools/native_progress.py --watch 60         # the bar, refreshed in place every 60 s (Ctrl+C)
    python tools/native_progress.py --detail           # per model, round and log
    python tools/native_progress.py native_work/pilot

Per model: calls answered (first round / retry / second opinion), errors, cost, tokens, the pace over the last
10 minutes and the time left for the first round; from the logs: flex waits ("no capacity") and the last lines.
The database is opened read-only and closed after each refresh, so the running job is never blocked
(2026-10-27: a long-lived reader stopped the FR run with "database is locked").
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
import time
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "build" / "azure_review.db"


def read_log(path: Path) -> str:
    if not path.exists():
        return ""
    raw = path.read_bytes()
    encoding = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8"
    return raw.decode(encoding, errors="replace")


def generation_state(work: Path) -> tuple[bool, dict | None]:
    """V8 has generation plus one retry, without the legacy Sol second opinion."""
    text = read_log(work / "run_luna_medium_v8.log")
    result = ROOT / "reports" / f"native_{work.name}" / "worker_result.json"
    status = json.loads(result.read_text(encoding="utf-8-sig")) if result.exists() else None
    return bool(re.search(r"^1\. tur:", text, re.MULTILINE)), status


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
    first_finished, worker_status = generation_state(work)
    if worker_status:
        out.append(f"  durum: {worker_status['status']} (üretim çıkışı: {worker_status.get('generation_exit_code')})")
    elif first_finished:
        out.append("  İlk tur tamamlandı; otomatik düzeltme turu çalışıyor. İlk tur yüzdesi artık ilerlemeyi göstermez.")
    if not rows:
        out.append("  henüz çağrı yok")
    for model, effort, first, retry, second, err, cost, inp, cached, outp, t0, t1 in rows:
        first, retry, second, err = first or 0, retry or 0, second or 0, err or 0
        line = f"  {model} {effort}: "
        if first and first_finished:
            line += f"ilk tur: {total} parti işlendi, {first} başarılı yanıt, {total-first} yanıtsız/başarısız"
        elif first:
            line += f"1. tur {first}/{total} (%{100 * first / max(total, 1):.1f})"
        if retry:
            line += f", tekrar {retry}"
        if second:
            line += f", ikinci görüş {second}"
        line += f", hata {err} | ${cost:.3f} | girdi {inp:,} (önbellek {cached:,}) çıktı {outp:,}"
        out.append(line)
        per10 = pace.get(model, 0)
        if first and first < total and not first_finished:
            if per10:
                left = (total - first) / per10 * 10
                out.append(f"    son 10 dk: {per10} çağrı → 1. tur için ~{left / 60:.1f} saat; "
                           f"tahmini 1. tur maliyeti ~${cost / first * total:.2f}")
            else:
                out.append("    son 10 dk: çağrı yok (flex bekliyor olabilir)")
    for log in sorted(work.glob("run_*.log")):
        lines = read_log(log).splitlines()
        waits = sum("flex bekleniyor" in x or "no_capacity" in x for x in lines)
        tail = [x for x in lines if x.strip()][-2:]
        out.append(f"  {log.name}: {len(lines)} satır, flex beklemesi {waits}")
        out += [f"    {x[:150]}" for x in tail]
    return "\n".join(out)


def overall(work: Path) -> tuple[float, str, float, float | None]:
    """(percent of the whole job, what is running, $ spent, hours left or None). Weights: Luna's first pass 0–95 %,
    its retry round 95–97 %, Sol's second opinion 97–100 %."""
    total = max(len(list((work / "batches").glob("batch_*.txt"))), 1)
    name = work.name
    c = sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True, timeout=5)
    try:
        first, cost = c.execute("SELECT sum(ok=1 AND batch LIKE 'batch_%' AND model='luna'), coalesce(sum(cost_usd), 0) "
                                "FROM calls WHERE work LIKE ?", (f"%{name}",)).fetchone()
        second = c.execute("SELECT count(*) FROM calls WHERE work LIKE ? AND ok=1 AND batch LIKE 'second_%'",
                           (f"%{name}",)).fetchone()[0]
        since = (datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat(timespec="seconds")
        recent = c.execute("SELECT count(*) FROM calls WHERE work LIKE ? AND ok=1 AND batch LIKE 'batch_%' "
                           "AND created_at >= ?", (f"%{name}", since)).fetchone()[0]
    finally:
        c.close()
    first = first or 0
    if (work / "run_luna_medium_v8.log").exists():
        first_finished, status = generation_state(work)
        if status:
            if status.get("generation_exit_code") == 0:
                return 100.0, "üretim bitti; inceleme bekliyor", cost, None
            return 95 * first / total, "üretim durdu; kontrol gerekiyor", cost, None
        if first_finished:
            retry = c_retry_count(work)
            return 95.0, f"otomatik düzeltme turu: {retry} başarılı yanıt", cost, None
        left = (total - first) / recent * 10 / 60 if recent else None
        return 95 * first / total, "Luna yazıyor", cost, left
    luna_log = work / "run_luna.log"
    sol_log = work / "run_sol_second.log"
    luna_txt = luna_log.read_text(encoding="utf-8", errors="replace") if luna_log.exists() else ""
    sol_txt = sol_log.read_text(encoding="utf-8", errors="replace") if sol_log.exists() else ""
    if "SOL EXIT" in sol_txt:
        return 100.0, "bitti", cost, 0.0
    if "LUNA EXIT" in luna_txt:
        m = re.search(r"(\d+) çağrı", sol_txt)
        n = int(m.group(1)) if m else 0
        return 97 + 3 * min(second / n, 1) if n else 97.0, "Sol ikinci görüş", cost, None
    if first >= total:
        return 95.0 + (1.0 if "tekrar" in luna_txt else 0.0), "Luna düzeltme turu", cost, None
    left = (total - first) / recent * 10 / 60 if recent else None
    waiting = recent == 0 and ("flex bekleniyor" in luna_txt[-3000:])
    return 95 * first / total, "flex kapasitesi bekleniyor" if waiting else "Luna yazıyor", cost, left


def c_retry_count(work: Path) -> int:
    with closing(sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True, timeout=5)) as conn:
        return conn.execute("SELECT count(*) FROM calls WHERE work LIKE ? AND ok=1 AND batch LIKE 'retry_%'",
                            (f"%{work.name}",)).fetchone()[0]


def v8_bar(work: Path) -> str:
    first_finished, status = generation_state(work)
    log = read_log(work / "run_luna_medium_v8.log")
    report = ROOT / "reports" / f"native_{work.name}"
    if status and status.get("generation_exit_code") == 0:
        return f"Üretim   [{'█' * 30}] %100.0"
    if first_finished:
        phase = "Düzeltme"
        done = len(set(re.findall(r"\b(retry_[a-z]+_\d+):", log)))
        plan = report / "retry_plan.json"
        if not plan.exists():
            return f"{phase} [{'░' * 30}] {done} parti tamamlandı; toplam hesaplanıyor"
        total = json.loads(plan.read_text(encoding="utf-8-sig"))["total_batches"]
    else:
        phase = "Üretim  "
        done = len(set(re.findall(r"\b(batch_[a-z]+_\d+):", log)))
        total = len(list((work / "batches").glob("batch_*.txt")))
    pct = min(99.9, 100 * done / max(total, 1))
    full = int(30 * pct / 100)
    suffix = " · son kontroller" if done >= total else ""
    if status and status.get("generation_exit_code") != 0:
        suffix = " · durdu"
    return f"{phase} [{'█' * full}{'░' * (30 - full)}] %{pct:5.1f}  {done}/{total}{suffix}"


def bar(work: Path) -> str:
    if (work / "run_luna_medium_v8.log").exists():
        return v8_bar(work)
    pct, what, cost, left = overall(work)
    n = 30
    full = int(round(pct / 100 * n))
    eta = f" | ~{left:.1f} saat kaldı" if left else ""
    percentage = "ilk tur bitti" if what.startswith("otomatik düzeltme turu:") else f"%{pct:5.1f}"
    return f"[{'█' * full}{'░' * (n - full)}] {percentage} | {what}{eta} | ${cost:.2f}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("work", nargs="?", default="native_work/full")
    ap.add_argument("--watch", type=int, metavar="SN", help="her SN saniyede yenile")
    ap.add_argument("--detail", action="store_true", help="model, tur ve log ayrıntıları")
    a = ap.parse_args()
    work = Path(a.work) if Path(a.work).is_absolute() else ROOT / a.work
    if not (work / "batches").exists():
        print(f"{work} bulunamadı")
        return 2
    previous_width = 0
    while True:
        try:
            if a.detail:
                print(snapshot(work) + "\n", flush=True)
            else:   # one line, rewritten in place
                line = bar(work)
                print("\r" + line + " " * max(previous_width - len(line), 0),
                      end="" if a.watch else "\n", flush=True)
                previous_width = len(line)
        except sqlite3.OperationalError as e:      # the job is writing right now: try again next time
            print(f"\rokunamadı ({e}); sonra tekrar denenecek", end="", flush=True)
        if not a.watch:
            return 0
        time.sleep(a.watch)


if __name__ == "__main__":
    sys.exit(main())
