"""Import explicitly authored missing-sense content without any API calls.

Dry run by default. Validate the entire batch before writing it atomically.
Native definitions/examples are deliberately outside this importer's scope.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from wabeely import checks, db
from wabeely.config import load_config
from wabeely.fixes import check_fix, _now
from wabeely.lang import load_language
from wabeely.stages.senses import insert_approved_sense
from tools.add_missing_senses import LINE, sense_key_for

SOURCE = "codex_manual_missing_102"


def import_batch(cfg, conn, rows, allowed, *, apply=False):
    target = load_language(cfg.target_lang, cfg.path("languages_dir"))
    native = load_language(cfg.native_langs[0], cfg.path("languages_dir"))
    natives = set(cfg.native_langs)
    prepared, skipped, seen = [], [], set()
    for row in rows:
        lemma, pos, cefr, gloss = (row[k] for k in ("lemma", "pos", "cefr", "gloss"))
        tag = f"{lemma}|{pos}|{gloss}"
        if tag in seen:
            raise ValueError(f"duplicate batch identity: {tag}")
        seen.add(tag)
        if (lemma, pos, cefr, gloss) not in allowed:
            raise ValueError(f"not an approved candidate: {tag}")
        prior = conn.execute("SELECT 1 FROM manual_fixes WHERE source=? AND fix_key=? "
                             "AND field='add_sense' AND status='applied'", (SOURCE, tag)).fetchone()
        if prior:
            skipped.append(tag)
            continue
        word = conn.execute("SELECT * FROM words WHERE lang=? AND lemma=?", (target.code, lemma)).fetchone()
        if word is None:
            raise ValueError(f"missing word: {lemma}")
        restore_key = row.get("restore_sense_key")
        candidate_id = None
        if restore_key:
            # An explicit previous deletion is required: authors cannot choose
            # an arbitrary existing identity or silently overwrite a live sense.
            proof = conn.execute("SELECT 1 FROM manual_fixes WHERE fix_key=? AND field='drop_sense' "
                                 "AND status='applied'", (f"{lemma}:{restore_key}",)).fetchone()
            live = conn.execute("SELECT 1 FROM senses WHERE word_id=? AND sense_key=?",
                                (word["word_id"], restore_key)).fetchone()
            if not proof or live:
                raise ValueError(f"unproven or live restoration identity: {lemma}:{restore_key}")
            candidate = conn.execute("SELECT candidate_id FROM sense_candidates WHERE word_id=? AND sense_key=?",
                                     (word["word_id"], restore_key)).fetchone()
            candidate_id = candidate[0] if candidate else None
        problems = []
        for field in ("definition", "example"):
            problems += check_fix({"field": field, "new_value": row[field],
                                    "form_used": row.get("form_used", "")},
                                   {"pos": pos}, lemma, target, native, cfg.cefr_levels)
        if cefr not in cfg.cefr_levels:
            problems.append("invalid CEFR")
        if set(row["translations"]) != natives:
            problems.append("exactly the configured four native languages are required")
        for lang, values in row["translations"].items():
            if not isinstance(values, list) or not 1 <= len(values) <= 4 or len(set(values)) != len(values):
                problems.append(f"{lang}: expected 1–4 distinct equivalents")
                continue
            profile = load_language(lang, cfg.path("languages_dir"))
            for value in values:
                problems += checks.check_translation(value, max_words=4, lang=profile)
        gender = row.get("gender")
        if pos == "noun" and target.code in ("de", "es", "fr"):
            permitted = {"m", "f", "n"} if target.code == "de" else {"m", "f"}
            if gender not in permitted:
                problems.append("noun requires valid grammatical gender")
        if problems:
            raise ValueError(f"{lemma}: " + "; ".join(problems))
        prepared.append((row, word, tag, restore_key, candidate_id))
    created = []
    if apply:
        with conn:
            for row, word, tag, restore_key, candidate_id in prepared:
                siblings = conn.execute("SELECT sense_key,commonness FROM senses WHERE word_id=?",
                                        (word["word_id"],)).fetchall()
                sk = restore_key or sense_key_for(row["gloss"], {s["sense_key"] for s in siblings})
                common = max([s["commonness"] or 0 for s in siblings] + [0]) + 1
                sid = insert_approved_sense(conn, word, candidate_id, sk, row["pos"], row["gloss"],
                                           row["cefr"], False, True, common)
                if restore_key:
                    conn.execute("UPDATE concepts SET gloss_en=? WHERE concept_id=(SELECT concept_id FROM senses WHERE sense_id=?)",
                                 (row["gloss"], sid))
                    if candidate_id is not None:
                        conn.execute("UPDATE sense_candidates SET status='approved',pos=?,cefr=?,gloss=?,decided_by=? WHERE candidate_id=?",
                                     (row["pos"], row["cefr"], row["gloss"], SOURCE, candidate_id))
                if row.get("gender"):
                    conn.execute("UPDATE senses SET grammar=? WHERE sense_id=?",
                                 (json.dumps({"gender": row["gender"]}), sid))
                conn.execute("INSERT INTO definitions(sense_id,lang,text,decided_by) VALUES (?,?,?,?)",
                             (sid, target.code, row["definition"], SOURCE))
                conn.execute("INSERT INTO examples(sense_id,lang,text,form_used,decided_by) VALUES (?,?,?,?,?)",
                             (sid, target.code, row["example"], row.get("form_used"), SOURCE))
                for lang, values in row["translations"].items():
                    for rank, value in enumerate(values):
                        conn.execute("INSERT INTO translations(sense_id,lang,text,is_primary,decided_by) "
                                     "VALUES (?,?,?,?,?)", (sid, lang, value, int(rank == 0), SOURCE))
                conn.execute("UPDATE stage_status SET status='done',error=NULL,updated_at=? "
                             "WHERE entity='sense' AND entity_id=? AND stage='content'", (_now(), sid))
                conn.execute("INSERT INTO manual_fixes(source,fix_key,field,new_value,severity,reason,status,applied_at) "
                             "VALUES (?,?,'add_sense',?,'improvement',?,'applied',?)",
                             (SOURCE, tag, json.dumps({"sense_id": sid, "sense_key": sk, "content": row},
                                                     ensure_ascii=False),
                              "Authored directly by Codex at user's request; deterministic checks passed; no API audit.",
                              _now()))
                created.append({"sense_id": sid, "key": f"{row['lemma']}:{sk}"})
    return {"validated": len(prepared), "skipped": len(skipped), "created": created}


def main():
    ap = argparse.ArgumentParser(__doc__)
    ap.add_argument("file")
    ap.add_argument("--target", required=True)
    ap.add_argument("--candidates", default="reports/readiness_round_2026-10-30")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    cfg = load_config(target=args.target)
    allowed = set()
    for line in (Path(args.candidates) / f"{args.target}_missing.tsv").read_text(encoding="utf-8").splitlines():
        key, value, *_ = line.split("\t")
        match = LINE.match(value)
        if not match:
            raise ValueError(f"malformed candidate: {line}")
        pos, cefr, gloss = match.groups()
        allowed.add((key.split(":", 1)[0], pos, cefr, gloss))
    rows = [json.loads(s) for s in Path(args.file).read_text(encoding="utf-8").splitlines() if s.strip()]
    conn = db.connect(cfg.path("pipeline_db"))
    try:
        print(json.dumps(import_batch(cfg, conn, rows, allowed, apply=args.apply), ensure_ascii=False))
    finally:
        conn.close()


if __name__ == "__main__":
    main()
