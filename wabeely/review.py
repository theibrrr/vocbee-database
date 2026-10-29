"""`python -m wabeely review` exports the open review queue to CSV;
`python -m wabeely review --import file.csv` applies the user's decisions.

Fill in the `decision` column: accept | reject | edit
  sense:       accept (optionally override cefr / game_eligible) | reject
  translation: accept (keep current) | edit (fill `translation`)
  content:     accept (keep current) | edit (fill `definition` and/or `example`)
Rows with an empty decision are left open."""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from wabeely import checks, csvio, db
from wabeely.cefr import normalize_level
from wabeely.config import Config
from wabeely.stages.senses import insert_approved_sense

COLUMNS = ["review_id", "kind", "lang", "lemma", "pos", "sense_key", "gloss", "reason", "option_a", "option_b",
           "arbiter", "current", "decision", "cefr", "game_eligible", "translation", "definition", "example"]


def _options(kind: str, p: dict) -> tuple[str, str, str, str]:
    if kind == "sense":
        return json.dumps(p.get("vote_a"), ensure_ascii=False), json.dumps(p.get("vote_b"), ensure_ascii=False), \
            json.dumps(p.get("arbiter"), ensure_ascii=False), ""
    if kind == "translation":
        return p.get("a", ""), p.get("b", ""), json.dumps(p.get("arbiter"), ensure_ascii=False), p.get("current", "")
    if kind == "gender":   # decision 63: option_a = model, option_b = Wikidata/article-count hint
        return p.get("model", ""), p.get("hint", ""), "", p.get("model", "")
    cur = p.get("current", {})
    return "", "", json.dumps(p.get("arbiter"), ensure_ascii=False), f"DEF: {cur.get('definition', '')} | EX: {cur.get('example', '')}"


def export_review(cfg: Config) -> int:
    conn = db.connect(cfg.path("pipeline_db"))
    rows = conn.execute("SELECT * FROM review_queue WHERE status='open' ORDER BY review_id").fetchall()
    if not rows:
        print("İnceleme kuyruğu boş.")
        return 0
    out_dir = cfg.root / "review"
    out_dir.mkdir(exist_ok=True)
    path = out_dir / f"review_{datetime.now(timezone.utc):%Y%m%d_%H%M%S}.csv"
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csvio.writer(f)
        w.writerow(COLUMNS)
        for r in rows:
            p = json.loads(r["payload"])
            a, b, arb, cur = _options(r["kind"], p)
            w.writerow([r["review_id"], r["kind"], r["lang"], p.get("lemma"), p.get("pos"), p.get("sense_key"),
                        p.get("gloss"), r["reason"], a, b, arb, cur, "", "", "", "", "", ""])
    print(f"{len(rows)} kayıt yazıldı: {path.relative_to(cfg.root)}")
    print("`decision` sütununu doldurup `python -m wabeely review --import <dosya>` ile geri alın.")
    return 0


def _maybe_close_sense(conn, sense_id: int) -> None:
    open_n = conn.execute("SELECT COUNT(*) FROM review_queue WHERE entity='sense' AND entity_id=? AND status='open'",
                          (sense_id,)).fetchone()[0]
    if open_n == 0:
        conn.execute("UPDATE stage_status SET status='done' WHERE entity='sense' AND entity_id=? AND stage='content'",
                     (sense_id,))


def import_review(cfg: Config, path: str) -> int:
    conn = db.connect(cfg.path("pipeline_db"))
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    applied, skipped, warnings = 0, 0, []
    rows = csvio.read_dicts(path)
    with conn:
        for row in rows:
            decision = (row.get("decision") or "").strip().lower()
            if not decision:
                skipped += 1
                continue
            rq = conn.execute("SELECT * FROM review_queue WHERE review_id=? AND status='open'",
                              (int(row["review_id"]),)).fetchone()
            if rq is None:
                warnings.append(f"review_id {row['review_id']}: açık kayıt yok, atlandı")
                continue
            p = json.loads(rq["payload"])
            kind, eid = rq["kind"], rq["entity_id"]
            if kind == "sense":
                cand = conn.execute("SELECT * FROM sense_candidates WHERE candidate_id=?", (eid,)).fetchone()
                if decision == "reject":
                    conn.execute("UPDATE sense_candidates SET status='dropped', keep=0, decided_by='human' "
                                 "WHERE candidate_id=?", (eid,))
                elif decision in ("accept", "edit"):
                    arb = p.get("arbiter") or {}
                    cefr = normalize_level(row.get("cefr")) or cand["cefr"] or arb.get("cefr")
                    ge_raw = (row.get("game_eligible") or "").strip().lower()
                    ge = {"1": 1, "true": 1, "e": 1, "evet": 1, "0": 0, "false": 0, "h": 0, "hayır": 0}.get(
                        ge_raw, cand["game_eligible"] if cand["game_eligible"] is not None else int(bool(arb.get("game_eligible"))))
                    if cefr is None or cefr not in cfg.cefr_levels:
                        warnings.append(f"review_id {rq['review_id']}: geçerli cefr gerekli, atlandı")
                        continue
                    word = conn.execute("SELECT * FROM words WHERE word_id=?", (cand["word_id"],)).fetchone()
                    ge = int(ge) if word["game_length_ok"] else 0
                    conn.execute("UPDATE sense_candidates SET status='approved', keep=1, cefr=?, game_eligible=?, "
                                 "decided_by='human' WHERE candidate_id=?", (cefr, ge, eid))
                    if not conn.execute("SELECT 1 FROM senses WHERE word_id=? AND sense_key=?",
                                        (cand["word_id"], cand["sense_key"])).fetchone():
                        insert_approved_sense(conn, word, eid, cand["sense_key"], cand["pos"], cand["gloss"], cefr,
                                              False, bool(ge), cand["commonness"])
                else:
                    warnings.append(f"review_id {rq['review_id']}: bilinmeyen karar {decision!r}")
                    continue
                still = conn.execute("SELECT COUNT(*) FROM review_queue q JOIN sense_candidates c ON q.entity='candidate' "
                                     "AND q.entity_id=c.candidate_id WHERE c.word_id=? AND q.status='open' AND q.review_id!=?",
                                     (cand["word_id"], rq["review_id"])).fetchone()[0]
                if still == 0:
                    conn.execute("UPDATE stage_status SET status='done', updated_at=? WHERE entity='word' AND entity_id=? "
                                 "AND stage='senses'", (now, cand["word_id"]))
            elif kind == "translation":
                if decision == "edit":
                    text = (row.get("translation") or "").strip()
                    if checks.check_translation(text):
                        warnings.append(f"review_id {rq['review_id']}: translation boş/uzun, atlandı")
                        continue
                    conn.execute("DELETE FROM translations WHERE sense_id=? AND lang=?", (eid, rq["lang"]))
                    conn.execute("INSERT INTO translations(sense_id, lang, text, is_primary, decided_by) VALUES (?,?,?,1,'human')",
                                 (eid, rq["lang"], text))
                elif decision == "accept":
                    conn.execute("UPDATE translations SET decided_by='human' WHERE sense_id=? AND lang=? AND is_primary=1",
                                 (eid, rq["lang"]))
                else:
                    warnings.append(f"review_id {rq['review_id']}: çeviri için accept/edit kullanın")
                    continue
            elif kind == "gender":
                # accept = keep the model's gender; edit = the gender written in the "translation" column (m/f/n)
                if decision == "edit":
                    g = (row.get("translation") or "").strip().lower()
                    if g not in ("m", "f", "n"):
                        warnings.append(f"review_id {rq['review_id']}: cinsiyet m/f/n olmalı (translation sütunu), atlandı")
                        continue
                    conn.execute("UPDATE senses SET grammar=? WHERE sense_id=?", (json.dumps({"gender": g}), eid))
                elif decision != "accept":
                    warnings.append(f"review_id {rq['review_id']}: cinsiyet için accept/edit kullanın")
                    continue
            elif kind == "content":
                if decision == "edit":
                    lemma = p.get("lemma", "")
                    dtext = (row.get("definition") or "").strip()
                    etext = (row.get("example") or "").strip()
                    if dtext:
                        probs = checks.check_definition(dtext, lang=cfg.target_lang, lemma=lemma)
                        if probs:
                            warnings.append(f"review_id {rq['review_id']}: tanım uyarısı: {'; '.join(probs)}")
                        conn.execute("UPDATE definitions SET text=?, decided_by='human' WHERE sense_id=? AND lang=?",
                                     (dtext, eid, cfg.target_lang))
                    if etext:
                        probs = checks.check_example(etext, lang=cfg.target_lang, lemma=lemma)
                        if probs:
                            warnings.append(f"review_id {rq['review_id']}: örnek uyarısı: {'; '.join(probs)}")
                        conn.execute("UPDATE examples SET text=?, form_used=NULL, decided_by='human' WHERE sense_id=? AND lang=?",
                                     (etext, eid, cfg.target_lang))
                elif decision == "accept":
                    # target texts only: native ones (decision 90) are reviewed on their own
                    conn.execute("UPDATE definitions SET decided_by='human' WHERE sense_id=? AND lang=?",
                                 (eid, cfg.target_lang))
                    conn.execute("UPDATE examples SET decided_by='human' WHERE sense_id=? AND lang=?",
                                 (eid, cfg.target_lang))
                else:
                    warnings.append(f"review_id {rq['review_id']}: içerik için accept/edit kullanın")
                    continue
            conn.execute("UPDATE review_queue SET status='resolved', resolution=? WHERE review_id=?",
                         (json.dumps({k: row.get(k) for k in COLUMNS[12:]}, ensure_ascii=False), rq["review_id"]))
            if kind in ("translation", "content"):
                _maybe_close_sense(conn, eid)
            applied += 1
    print(f"Uygulanan: {applied}, boş bırakılan: {skipped}")
    for w in warnings:
        print("  UYARI: " + w)
    return 0
