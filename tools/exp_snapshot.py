"""Model-architecture experiment (2026-10-19): snapshot the pilot words of a target DB after one variant run.

    python tools/exp_snapshot.py build/exp/config_v1_arbiter_v4pro.yaml tr review_work_exp/v1 --since 2026-10-19T12:00:00Z

Writes <out>/batches/batch_001.txt + entries.json + index.json (same format as build_review_batches.py, so the
review agents can read it) and <out>/metrics.json: senses, agreement rates, arbiter share and the real cost of the
calls made since --since (by role and model). Read only; no API.
"""
import argparse
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from wabeely.config import load_config  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("config")
ap.add_argument("target")
ap.add_argument("out")
ap.add_argument("--since", required=True)
ap.add_argument("--native", default="en", help="one or more native languages, comma-separated (en,tr)")
ap.add_argument("--db", default=None, help="read this pipeline DB instead of the config's")
a = ap.parse_args()
cfg = load_config(a.config, target=a.target)
natives = [x for x in a.native.split(",") if x]
dbp = Path(a.db) if a.db else cfg.path("pipeline_db")
c = sqlite3.connect(f"file:{dbp.as_posix()}?mode=ro", uri=True)
c.row_factory = sqlite3.Row
pilot = [ln.split("#")[0].strip() for ln in (ROOT / cfg.raw["pilot"]["word_list"]).read_text(encoding="utf-8").splitlines()
         if ln.split("#")[0].strip()]
words = {r["lemma"]: r for r in c.execute(
    f"SELECT * FROM words WHERE lang=? AND lemma IN ({','.join('?' * len(pilot))})", (a.target, *pilot))}
entries, blocks = {}, []
for lemma in sorted(words):
    w = words[lemma]
    rows = c.execute("""SELECT s.* FROM senses s JOIN stage_status st ON st.entity='sense' AND st.entity_id=s.sense_id
                        AND st.stage='content' AND st.status IN ('done','review') WHERE s.word_id=?
                        ORDER BY s.commonness""", (w["word_id"],)).fetchall()
    if not rows:
        continue
    lines = [f"## WORD: {lemma}" + ("   (too long/short for the puzzle wheel)" if not w["game_length_ok"] else "")]
    for s in rows:
        d = c.execute("SELECT text FROM definitions WHERE sense_id=? AND lang=?", (s["sense_id"], w["lang"])).fetchone()
        e = c.execute("SELECT text FROM examples WHERE sense_id=? AND lang=?", (s["sense_id"], w["lang"])).fetchone()
        k = f"{lemma}:{s['sense_key']}"
        gram = json.loads(s["grammar"]) if "grammar" in s.keys() and s["grammar"] else {}
        entries[k] = dict(lemma=lemma, sense_key=s["sense_key"], pos=s["pos"], cefr=s["cefr"], gender=gram.get("gender", ""),
                          game=s["game_eligible"], gloss=s["gloss"], definition=d and d[0], example=e and e[0])
        lines += [f"[{k}] {s['pos']} · {s['cefr']} · {'game' if s['game_eligible'] else 'no-game'}"
                  + (f" · gender {gram['gender']}" if gram.get("gender") else ""),
                  f"  gloss: {s['gloss']}", f"  definition: {d and d[0]}", f"  example: {e and e[0]}"]
        for nat in natives:
            tr = [x[0] for x in c.execute("SELECT text FROM translations WHERE sense_id=? AND lang=? "
                                          "ORDER BY is_primary DESC, rowid", (s["sense_id"], nat))]
            entries[k][nat] = tr
            if nat == natives[0]:
                entries[k]["tr"] = tr      # collect_review.py reads "tr" as the primary list
            lines.append(f"  {nat}: {tr[0] if tr else '-'}" + (f"   | alternatives: {' / '.join(tr[1:])}" if len(tr) > 1 else ""))
    blocks.append("\n".join(lines))
out = Path(a.out)
(out / "batches").mkdir(parents=True, exist_ok=True)
(out / "results").mkdir(exist_ok=True)
(out / "batches" / "batch_001.txt").write_text("\n\n".join(blocks) + "\n", encoding="utf-8")
(out / "entries.json").write_text(json.dumps(entries, ensure_ascii=False), encoding="utf-8")
(out / "index.json").write_text(json.dumps([{"batch": "batch_001", "senses": len(entries)}]), encoding="utf-8")

ids = [w["word_id"] for w in words.values()]
q = ",".join("?" * len(ids))
cost = [dict(r) for r in c.execute(
    """SELECT role, model, COUNT(*) paid_calls, SUM(CASE WHEN status='error' THEN 1 ELSE 0 END) errors,
              ROUND(SUM(cost_usd), 4) usd, SUM(output_tokens) out_tok, SUM(reasoning_tokens) reason_tok
       FROM llm_calls WHERE created_at >= ? GROUP BY role, model""", (a.since,))]
sense_ids = [r[0] for r in c.execute(f"SELECT sense_id FROM senses WHERE word_id IN ({q})", ids)]
agree = {r["stage"]: [r["ok"], r["n"]] for r in c.execute(
    f"""SELECT stage, SUM(agreed) ok, COUNT(*) n FROM comparisons
        WHERE (entity='word' AND entity_id IN ({q})) OR (entity='sense' AND entity_id IN ({','.join('?' * len(sense_ids)) or 'NULL'}))
        GROUP BY stage""", (*ids, *sense_ids))}
metrics = {"words": len(words), "senses": len(entries), "cost": cost,
           "cost_total_usd": round(sum(x["usd"] or 0 for x in cost), 4), "agreement": agree,
           "open_review": c.execute(f"SELECT COUNT(*) FROM review_queue WHERE status='open'").fetchone()[0]}
(out / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"{len(words)} kelime, {len(entries)} anlam, maliyet ${metrics['cost_total_usd']} -> {out}")
