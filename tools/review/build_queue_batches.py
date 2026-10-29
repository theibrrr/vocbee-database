"""Open review queue of a target → batch files for Claude review agents (decision 65).

The queue holds senses whose content or translation the two models and the arbiter could not settle; they are
not in content.db, so the normal review batches never show them.

    python tools/review/build_queue_batches.py tr review_work_tr_queue [--size 120] [--native en]

Writes <out>/batches/queue_NNN.txt and <out>/queue_items.json (review_id → item). The agent answers per item
(AGENT_QUEUE.md); tools/review/apply_queue_decisions.py turns the answers into a review CSV + fixes JSONL.
"""
import argparse
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from wabeely import checks  # noqa: E402
from wabeely.config import load_config  # noqa: E402
from wabeely.lang import load_language  # noqa: E402
from wabeely.stages.content import example_length_for  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("target")
ap.add_argument("out")
ap.add_argument("--size", type=int, default=120)
ap.add_argument("--native", default="en", help="native languages, comma-separated (e.g. en,tr)")
a = ap.parse_args()
natives = [x for x in a.native.split(",") if x]
cfg = load_config(target=a.target)
prof = load_language(a.target, cfg.path("languages_dir"))
lo, hi = example_length_for(prof)
c = sqlite3.connect(f"file:{cfg.path('pipeline_db').as_posix()}?mode=ro", uri=True)
c.row_factory = sqlite3.Row
ACTIVE = "EXISTS (SELECT 1 FROM lexemes l JOIN lexeme_sources ls USING(lexeme_id) WHERE l.word_id=w.word_id)"

items, blocks = {}, []
for r in c.execute("SELECT * FROM review_queue WHERE status='open' ORDER BY review_id"):
    p = json.loads(r["payload"])
    if r["kind"] == "translation" and r["lang"] not in natives:
        continue
    if r["kind"] == "sense":
        cand = c.execute("SELECT * FROM sense_candidates WHERE candidate_id=?", (r["entity_id"],)).fetchone()
        w = c.execute(f"SELECT w.*, ({ACTIVE}) act FROM words w WHERE word_id=?", (cand["word_id"],)).fetchone()
        if not w["act"]:
            continue
        others = [x[0] for x in c.execute("SELECT sense_key FROM senses WHERE word_id=?", (w["word_id"],))]
        item = dict(review_id=r["review_id"], kind="sense", lemma=w["lemma"], pos=cand["pos"],
                    sense_key=cand["sense_key"], gloss=cand["gloss"], vote_a=p.get("vote_a"), vote_b=p.get("vote_b"),
                    arbiter=p.get("arbiter"), other_senses=others)
        text = (f"[{r['review_id']}] SENSE  {w['lemma']} ({cand['pos']})  {cand['sense_key']}: {cand['gloss']}\n"
                f"  other approved senses of the word: {', '.join(others) or '-'}\n"
                f"  model A: {json.dumps(p.get('vote_a'), ensure_ascii=False)}\n"
                f"  model B: {json.dumps(p.get('vote_b'), ensure_ascii=False)}\n"
                f"  arbiter: {json.dumps(p.get('arbiter'), ensure_ascii=False)}")
    else:
        s = c.execute(f"SELECT s.*, w.lemma, ({ACTIVE}) act FROM senses s JOIN words w USING(word_id) "
                      "WHERE s.sense_id=?", (r["entity_id"],)).fetchone()
        if s is None or not s["act"]:
            continue
        lang = c.execute("SELECT lang FROM words WHERE word_id=?", (s["word_id"],)).fetchone()[0]
        d = c.execute("SELECT text FROM definitions WHERE sense_id=? AND lang=?", (s["sense_id"], lang)).fetchone()
        e = c.execute("SELECT text, form_used FROM examples WHERE sense_id=? AND lang=?", (s["sense_id"], lang)).fetchone()
        trs = {n: [x[0] for x in c.execute("SELECT text FROM translations WHERE sense_id=? AND lang=? "
                                           "ORDER BY is_primary DESC, rowid", (s["sense_id"], n))] for n in natives}
        tr = trs[natives[0]]
        gram = json.loads(s["grammar"]) if "grammar" in s.keys() and s["grammar"] else {}
        d, ex = (d[0] if d else ""), (e[0] if e else "")
        probs = []
        if d:
            probs += checks.check_definition(d, lang=a.target, lemma=s["lemma"])
            probs += checks.check_definition_form(d, pos=s["pos"], profile=prof)
        if ex:
            probs += checks.check_example(ex, lang=a.target, lemma=s["lemma"], min_words=lo, max_words=hi)
        item = dict(review_id=r["review_id"], kind=r["kind"], lang=r["lang"], lemma=s["lemma"], pos=s["pos"],
                    sense_key=s["sense_key"], gloss=s["gloss"], cefr=s["cefr"], definition=d, example=ex,
                    translations=tr, translations_by_lang=trs, gender=gram.get("gender", ""), problems=probs,
                    arbiter=p.get("arbiter"), a=p.get("a"), b=p.get("b"), model=p.get("model"), hint=p.get("hint"))
        head = {"content": "CONTENT", "translation": f"TRANSLATION ({r['lang']})",
                "gender": "GENDER"}.get(r["kind"], r["kind"].upper())
        text = (f"[{r['review_id']}] {head}  {s['lemma']} ({s['pos']}, {s['cefr']})  {s['sense_key']}: {s['gloss']}\n"
                f"  definition: {d}\n  example: {ex}\n"
                + "".join(f"  {n}: {' / '.join(trs[n]) or '-'}\n" for n in natives)
                + (f"  gender: {gram.get('gender') or '-'}\n" if gram.get("gender") or r["kind"] == "gender" else "")
                + f"  automatic check problems: {'; '.join(probs) or 'none'}")
        if r["kind"] == "translation":
            text += f"\n  translator A: {p.get('a')}   translator B: {p.get('b')}"
        if r["kind"] == "gender":
            text += f"\n  model gender: {p.get('model')}   dictionary/article-count hint: {p.get('hint')}"
        text += f"\n  arbiter: {json.dumps(p.get('arbiter'), ensure_ascii=False)[:600]}"
    items[str(r["review_id"])] = item
    blocks.append(text)

out = Path(a.out)
(out / "batches").mkdir(parents=True, exist_ok=True)
for i in range(0, len(blocks), a.size):
    (out / "batches" / f"queue_{i // a.size + 1:03d}.txt").write_text("\n\n".join(blocks[i:i + a.size]) + "\n",
                                                                    encoding="utf-8")
(out / "queue_items.json").write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(items), "kayıt ->", (len(blocks) + a.size - 1) // a.size, "parti")
