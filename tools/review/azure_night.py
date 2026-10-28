"""Unattended full review of one language with Azure Sol (decision 82–84). PAID: run only with the user's approval.

For every set (a WORK subfolder made by build_cloud_batches.py, with its rules file) it runs tools/review/azure_review.py:
review, then verification of the proposals. A batch that failed (flex 429s beyond the retries, timeouts) is sent
again in the next pass, up to --passes; batches already answered are read from build/azure_review.db and cost
nothing. Two sets run at a time. Stops before a pass when the money spent on WORK reaches --max-cost.
Progress and the final line ("ALL DONE" or "STOPPED: ...") go to WORK/status.txt and stdout.

    python tools/review/azure_night.py review_work_azure_es --max-cost 35 \
        --set es=tools/review/RULES_es.md --set en=tools/review/RULES_translation_es.md \
        --set tr=tools/review/RULES_translation_es.md --set de=tools/review/RULES_translation_es.md
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools" / "review" / "azure_review.py"
DB = ROOT / "build" / "azure_review.db"


def log(work: Path, msg: str) -> None:
    line = f"{datetime.now():%Y-%m-%d %H:%M} {msg}"
    print(line, flush=True)
    with open(work / "status.txt", "a", encoding="utf-8") as f:
        f.write(line + "\n")


def spent(work: Path) -> float:
    if not DB.exists():
        return 0.0
    c = sqlite3.connect(DB, timeout=120)
    like = str(work).replace("/", "\\") + "\\%"
    v = c.execute("SELECT coalesce(sum(cost_usd),0) FROM calls WHERE ok=1 AND (work LIKE ? OR work LIKE ?)",
                  (like, str(work).replace("\\", "/") + "/%")).fetchone()[0]
    c.close()
    return float(v)


def missing(sub: Path) -> tuple[list[str], list[str]]:
    """Batches without a review, and batches whose proposals are not verified yet."""
    res = sub / "results_sol_medium"
    no_review, no_verify = [], []
    for bf in sorted((sub / "batches").glob("batch_*.txt")):
        rp = res / f"{bf.stem}.review.json"
        if not rp.exists():
            no_review.append(bf.stem)
            continue
        if json.loads(rp.read_text(encoding="utf-8"))["fixes"] and not (res / f"{bf.stem}.verify.json").exists():
            no_verify.append(bf.stem)
    return no_review, no_verify


def run_set(sub: Path, rules: str, common: list[str]) -> subprocess.Popen:
    """Review, then verify, in one shell so the two sets of a pair run side by side."""
    py = sys.executable
    review = [py, str(TOOL), str(sub), "--rules", rules, *common]
    verify = review + ["--verify", "results_sol_medium"]
    logf = open(sub / "night.log", "a", encoding="utf-8")
    script = (f"import subprocess,sys; r=subprocess.run({review!r}).returncode; "
              f"v=subprocess.run({verify!r}).returncode; sys.exit(r or v)")
    return subprocess.Popen([py, "-c", script], stdout=logf, stderr=subprocess.STDOUT, cwd=ROOT,
                            env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("work")
    ap.add_argument("--set", action="append", required=True, metavar="SUB=RULES")
    ap.add_argument("--max-cost", type=float, required=True)
    ap.add_argument("--passes", type=int, default=3)
    ap.add_argument("--tier", default="flex")
    ap.add_argument("--instructions", default="v4")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    work = Path(a.work)
    sets = [(work / s.split("=", 1)[0], s.split("=", 1)[1]) for s in a.set]
    common = ["--model", "sol", "--effort", "medium", "--tier", a.tier, "--instructions", a.instructions,
              "--workers", str(a.workers)]
    total = sum(len(list((s / "batches").glob("*.txt"))) for s, _ in sets)
    log(work, f"START {work.name}: {len(sets)} set, {total} parti, sınır ${a.max_cost:.0f}, {a.tier}, {a.instructions}")
    for p in range(1, a.passes + 1):
        todo = [(s, r) for s, r in sets if any(missing(s))]
        if not todo:
            break
        if spent(work) >= a.max_cost:
            log(work, f"STOPPED: maliyet ${spent(work):.2f} >= sınır ${a.max_cost:.0f}")
            return
        log(work, f"tur {p}: {', '.join(s.name for s, _ in todo)}")
        for i in range(0, len(todo), 2):
            procs = [(s, run_set(s, r, common)) for s, r in todo[i:i + 2]]
            t0 = time.time()
            for s, pr in procs:
                pr.wait()
                nr, nv = missing(s)
                log(work, f"  {s.name}: bitti ({(time.time() - t0) / 60:.0f} dk), incelemesiz {len(nr)}, "
                          f"doğrulamasız {len(nv)}, harcanan ${spent(work):.2f}")
    left = {s.name: missing(s) for s, _ in sets}
    if any(nr or nv for nr, nv in left.values()):
        log(work, "STOPPED: eksik partiler kaldı " + json.dumps({k: [len(x) for x in v] for k, v in left.items()}))
    else:
        log(work, f"ALL DONE {work.name}: harcanan ${spent(work):.2f}")


if __name__ == "__main__":
    main()
