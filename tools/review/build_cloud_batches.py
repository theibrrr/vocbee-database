"""content.db -> review batches for the cloud review (decision 69). Like tools/build_review_batches.py, plus:
several native languages per entry, the noun gender, and a translation-only mode.

Full review of one target (every field), natives shown and checked:
    python tools/review/build_cloud_batches.py dist/content.db review_inbox/de/senses --lang de --natives en,tr
Translation-only review of one native language added to an already reviewed target:
    python tools/review/build_cloud_batches.py dist/content.db review_inbox/de/trans_en --lang en --natives tr,de --check de --size 300

Writes <out>/batches/batch_NNN.txt (a word is never split), entries.json (key → entry) and index.json.
"""
import argparse
import json
import sqlite3
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("db")
ap.add_argument("out")
ap.add_argument("--lang", required=True)
ap.add_argument("--natives", required=True, help="comma-separated, e.g. en,tr")
ap.add_argument("--check", default=None, help="translation-only: the one native language to check")
ap.add_argument("--size", type=int, default=150)
ap.add_argument("--keys", default=None, help="only these senses: a file of lemma:sense_key lines (tab + reason allowed; "
                "tools/review/select_translations.py, decision 71)")
a = ap.parse_args()
natives = [x for x in a.natives.split(",") if x]
only = ({line.split("	")[0] for line in Path(a.keys).read_text(encoding="utf-8").splitlines() if line.strip()}
        if a.keys else None)
out = Path(a.out)
(out / "batches").mkdir(parents=True, exist_ok=True)
(out / "results").mkdir(exist_ok=True)
c = sqlite3.connect(f"file:{Path(a.db).as_posix()}?mode=ro", uri=True)
rows = c.execute("""
  SELECT w.lemma, w.play_form, s.sense_id, s.sense_key, s.pos, s.cefr, s.game_eligible, co.gloss_en, s.grammar,
         (SELECT text FROM definitions d WHERE d.sense_id=s.sense_id AND d.lang=w.lang),
         (SELECT text FROM examples e WHERE e.sense_id=s.sense_id AND e.rank=1 AND e.lang=w.lang)
  FROM senses s JOIN words w USING(word_id) JOIN concepts co USING(concept_id)
  WHERE s.status='active' AND w.lang=? ORDER BY w.lemma, s.commonness""", (a.lang,)).fetchall()
words, entries = {}, {}
for lemma, play, sid, key, pos, cefr, game, gloss, grammar, d, ex in rows:
    k = f"{lemma}:{key}"
    gender = (json.loads(grammar) if grammar else {}).get("gender", "")
    e = dict(lemma=lemma, sense_key=key, pos=pos, cefr=cefr, game=game, gloss=gloss, gender=gender,
             definition=d, example=ex, sense_id=sid)
    for n in natives:
        e[n] = [t for (t,) in c.execute("SELECT text FROM translations WHERE sense_id=? AND native_lang=? ORDER BY rank",
                                        (sid, n))]
    if a.check and not e[a.check]:
        continue
    if only is not None and k not in only:
        continue
    entries[k] = e
    words.setdefault((lemma, play is None), []).append(k)


def block(lemma, nogame, keys):
    lines = [f"## WORD: {lemma}" + ("   (too long/short for the puzzle wheel)" if nogame and not a.check else "")]
    for k in keys:
        e = entries[k]
        head = f"[{k}] {e['pos']} · {e['cefr']}"
        if not a.check:
            head += f" · {'game' if e['game'] else 'no-game'}" + (f" · gender {e['gender']}" if e["gender"] else "")
        lines += [head, f"  gloss: {e['gloss']}", f"  definition: {e['definition']}", f"  example: {e['example']}"]
        for n in natives:
            tr = e[n]
            mark = "  <- CHECK" if a.check == n else ""
            lines.append(f"  {n}: {tr[0] if tr else '-'}" + (f"   | alternatives: {' / '.join(tr[1:])}" if len(tr) > 1 else "")
                         + mark)
    return "\n".join(lines)


index, cur, n, i = [], [], 0, 1


def flush():
    global cur, n, i
    if not cur:
        return
    name = f"batch_{i:03d}"
    (out / "batches" / f"{name}.txt").write_text("\n\n".join(b for b, _ in cur) + "\n", encoding="utf-8")
    index.append(dict(batch=name, senses=n, first=cur[0][1], last=cur[-1][1]))
    cur, n, i = [], 0, i + 1


for (lemma, nogame), keys in words.items():
    if n and n + len(keys) > a.size:
        flush()
    cur.append((block(lemma, nogame, keys), lemma))
    n += len(keys)
flush()
(out / "entries.json").write_text(json.dumps(entries, ensure_ascii=False), encoding="utf-8")
(out / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(entries), "senses ->", len(index), "batches ->", out)
