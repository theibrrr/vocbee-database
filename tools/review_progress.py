"""Progress of an Azure review run (decision 98). Free and read-only: counts the result files and reads the logs.

    python tools/review_progress.py review_work_dict_pilot              # one bar per model
    python tools/review_progress.py review_work_dict_pilot --watch 30   # refreshed every 30 s (Ctrl+C)

WORK holds one folder per target (en, tr, …) with batches/batch_NNN.txt; results are in
<target>/results_<model>_<effort>_<version>/batch_NNN.review.json and logs in <target>/run_<model>.log
(as written by the commands in the run). Cost comes from build/azure_review.db (opened read-only).
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "build" / "azure_review.db"


def lines(work: Path) -> list[str]:
    targets = sorted(d for d in work.iterdir() if (d / "batches").is_dir())
    total = sum(len(list((d / "batches").glob("batch_*.txt"))) for d in targets)
    # one bar per results folder kind (results_sol_medium_v2 → sol v2): a pilot and the full run are told apart
    kinds = sorted({p.name[len("results_"):] for d in targets for p in d.glob("results_*") if p.is_dir()})
    models = [k for k in kinds if not any(k != o and o.startswith(k) for o in kinds)] or kinds
    try:
        c = sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True, timeout=5)
        cost = dict(c.execute("SELECT model, coalesce(sum(cost_usd), 0) FROM calls WHERE ok=1 AND work LIKE ? "
                              "GROUP BY model", (f"%{work.name}%",)).fetchall())
        c.close()
    except sqlite3.OperationalError:
        cost = {}
    out = [f"[{datetime.now():%H:%M:%S}] {work.name}: {len(targets)} dil, {total} parti"]
    for kind in models:
        m = kind.split("_")[0]
        # .review.json (review) or .decisions.json (dictionary_followup, decision 100)
        done = sum(len(list((d / f"results_{kind}").glob("batch_*.*.json"))) for d in targets)
        state = "bitti" if done >= total else "çalışıyor"
        for d in targets:
            log = d / f"run_{m}.log"
            if not log.exists():
                continue
            tail = [x for x in log.read_text(encoding="utf-8", errors="replace").splitlines() if x.strip()][-1:]
            if tail and "429" in tail[0] and done < total:
                state = f"{d.name}: flex kapasitesi bekleniyor"
        pct = 100 * done / max(total, 1)
        full = int(round(pct / 100 * 30))
        out.append(f"  {kind:16} [{'█' * full}{'░' * (30 - full)}] %{pct:5.1f} | {done}/{total} parti | "
                   f"{m} toplam ${cost.get(m, 0):.3f} | {state}")
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("work")
    ap.add_argument("--watch", type=int, metavar="SN")
    a = ap.parse_args()
    work = Path(a.work) if Path(a.work).is_absolute() else ROOT / a.work
    if not work.is_dir():
        print(f"{work} bulunamadı")
        return 2
    while True:
        text = lines(work)
        if a.watch:
            print("\033[2J\033[H" + "\n".join(text), flush=True)
            time.sleep(a.watch)
        else:
            print("\n".join(text))
            return 0


if __name__ == "__main__":
    sys.exit(main())
