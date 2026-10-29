"""content.db -> review batches (~150 senses, a word never split) + entries.json + index.json.
Usage: python tools/build_review_batches.py dist/content.db review/  [--size 150] [--native tr]
       [--lang tr] [--new-vs ../vocbee-app/assets/db/content.db]   (decision 65: one target of a multi-target
       content.db; --new-vs keeps only senses whose id is not in an older, already reviewed content.db)"""
import argparse, json, sqlite3
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("db"); ap.add_argument("out")
ap.add_argument("--size", type=int, default=150); ap.add_argument("--native", default="tr")
ap.add_argument("--lang", default=None); ap.add_argument("--new-vs", default=None)
a = ap.parse_args()
old_ids = set()
if a.new_vs:
    old = sqlite3.connect(f"file:{Path(a.new_vs).as_posix()}?mode=ro", uri=True)
    old_ids = {r[0] for r in old.execute("SELECT sense_id FROM senses")}
    old.close()
out = Path(a.out); (out / "batches").mkdir(parents=True, exist_ok=True)
c = sqlite3.connect(a.db)
rows = c.execute("""
  SELECT w.lemma, w.play_form, s.sense_id, s.sense_key, s.pos, s.cefr, s.game_eligible, co.gloss_en,
         (SELECT text FROM definitions d WHERE d.sense_id=s.sense_id AND d.lang=w.lang),
         (SELECT text FROM examples e WHERE e.sense_id=s.sense_id AND e.rank=1 AND e.lang=w.lang)
  FROM senses s JOIN words w USING(word_id) JOIN concepts co USING(concept_id)
  WHERE s.status='active' AND (? IS NULL OR w.lang = ?) ORDER BY w.lemma, s.commonness""", (a.lang, a.lang)).fetchall()
words, entries = {}, {}
for lemma, play, sid, key, pos, cefr, game, gloss, d, ex in rows:
    if sid in old_ids:
        continue
    tr = [t for (t,) in c.execute("SELECT text FROM translations WHERE sense_id=? AND native_lang=? ORDER BY rank", (sid, a.native))]
    k = f"{lemma}:{key}"
    entries[k] = dict(lemma=lemma, sense_key=key, pos=pos, cefr=cefr, game=game, gloss=gloss, definition=d, example=ex, tr=tr)
    words.setdefault((lemma, play is None), []).append(k)

def block(lemma, nogame, keys):
    head = f"## WORD: {lemma}" + ("   (too long/short for the puzzle wheel)" if nogame else "")
    lines = [head]
    for k in keys:
        e = entries[k]
        lines += [f"[{k}] {e['pos']} · {e['cefr']} · {'game' if e['game'] else 'no-game'}",
                  f"  gloss: {e['gloss']}", f"  definition: {e['definition']}", f"  example: {e['example']}",
                  f"  {a.native}: {e['tr'][0]}" + (f"   | alternatives: {' / '.join(e['tr'][1:])}" if len(e['tr']) > 1 else "")]
    return "\n".join(lines)

index, cur, n, i = [], [], 0, 1
def flush():
    global cur, n, i
    if not cur: return
    name = f"batch_{i:03d}"
    (out / "batches" / f"{name}.txt").write_text("\n\n".join(b for b, _ in cur) + "\n", encoding="utf-8")
    index.append(dict(batch=name, senses=n, first=cur[0][1], last=cur[-1][1]))
    cur, n, i = [], 0, i + 1
for (lemma, nogame), keys in words.items():
    if n and n + len(keys) > a.size: flush()
    cur.append((block(lemma, nogame, keys), lemma)); n += len(keys)
flush()
json.dump(entries, open(out / "entries.json", "w", encoding="utf-8"), ensure_ascii=False)
json.dump(index, open(out / "index.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(entries), "senses ->", len(index), "batches")
