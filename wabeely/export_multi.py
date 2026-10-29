"""`python -m wabeely export` with `export.targets` (decision 65): every target's working database
(config targets.<lang>.pipeline_db) goes into ONE dist/content.db — the file the app ships.

What a sense needs to be exported:
  * its word still has an active source (words that only Openjam brought in, or candidates that were renamed,
    are left out — their rows stay in the pipeline DB);
  * content stage `done`, a definition, an example and a primary translation into at least one exported native
    language of its target (each target × native pair gets the senses translated into that native);
  * a level in export.targets.<lang>.levels.

On top of content schema v2 (additive, the app keeps working): examples.highlight_start / highlight_end
(decision 63), senses.grammar (gender, decision 62), words.freq_rank (candidate lists), meta.pairs.
IDs come from the permanent registry with language-prefixed keys (en:bank:money_institution), so the English
IDs of 1.x stay the same.
"""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from wabeely import checks, db, hints, morph
from wabeely import native as native_text
from wabeely.config import Config, apply_target
from wabeely.export import CONTENT_SCHEMA, CONTENT_SCHEMA_VERSION, write_summary
from wabeely.ids import IdRegistry
from wabeely.lang import load_language
from wabeely.morph import wikidata
from wabeely.sources.base import read_source_meta

LEVELS = ["A1", "A2", "B1", "B2", "C1"]
ACTIVE = ("EXISTS (SELECT 1 FROM lexemes l JOIN lexeme_sources ls ON ls.lexeme_id=l.lexeme_id "
          "WHERE l.word_id = w.word_id)")


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def multi_schema() -> str:
    """Content schema v2 + the additive columns of decision 63 and decision 99 (the app builds the hints itself from
    these tables, so the hints table can go later): gives_away next to the text a hint is made of, and the blanked
    ranges of the rank-1 example ("5-11" or "5-11;30-38", code points)."""
    a = "    text       TEXT NOT NULL,\n    UNIQUE (sense_id, lang, rank)\n);"
    assert a in CONTENT_SCHEMA
    return CONTENT_SCHEMA.replace(a, "    text       TEXT NOT NULL,\n"
                                     "    highlight_start INTEGER,             -- the word in the sentence: text[start:end]\n"
                                     "    highlight_end   INTEGER,             -- (code points, 0-based, end excluded)\n"
                                     "    UNIQUE (sense_id, lang, rank)\n);", 1) + """
ALTER TABLE definitions  ADD COLUMN gives_away INTEGER NOT NULL DEFAULT 0;  -- as a hint, nearly gives the word away
ALTER TABLE translations ADD COLUMN gives_away INTEGER NOT NULL DEFAULT 0;  -- rank 1 is the translation hint
ALTER TABLE examples     ADD COLUMN gives_away INTEGER NOT NULL DEFAULT 0;  -- the blanked sentence (rank 1)
ALTER TABLE examples     ADD COLUMN highlights TEXT;                        -- rank 1: the blanked ranges "a-b;c-d"
"""


def spans_text(spans: list[tuple[int, int]]) -> str | None:
    """Decision 99: the blanked ranges of the cloze, "a-b" or "a-b;c-d" for a blank of more than one piece (Seine
    Darstellung ____ nicht mit den Fakten ____.). Always written, so the app never has to guess from the highlight."""
    return ";".join(f"{a}-{b}" for a, b in spans) or None


def write_gives_away(out: sqlite3.Connection, hint_rows: list[tuple], spans: dict[tuple[int, str], list]) -> None:
    """Decision 99: the hint's gives_away on the row it is made of, and the multi-piece blank of each rank-1 example."""
    for sid, kind, lang, _text, ga in hint_rows:
        if kind in ("definition", "native_definition"):
            out.execute("UPDATE definitions SET gives_away=? WHERE sense_id=? AND lang=?", (ga, sid, lang))
        elif kind == "translation":
            out.execute("UPDATE translations SET gives_away=? WHERE sense_id=? AND native_lang=? AND rank=1",
                        (ga, sid, lang))
        elif kind in ("cloze", "native_cloze"):
            out.execute("UPDATE examples SET gives_away=?, highlights=? WHERE sense_id=? AND lang=? AND rank=1",
                        (ga, spans_text(spans.get((sid, lang)) or []), sid, lang))


def target_config(cfg: Config, target: str) -> Config:
    return Config(raw=apply_target(cfg.raw, target), root=cfg.root)


def exportable(conn: sqlite3.Connection, target: str, natives: list[str], levels: list[str],
               skip: frozenset) -> tuple[list[sqlite3.Row], dict]:
    rows = conn.execute(
        f"""SELECT s.*, w.lemma, w.lang, w.game_length_ok, w.extra AS word_extra, c.concept_key, c.gloss_en, c.ili,
                   st.status AS content_status, {ACTIVE} AS active
            FROM senses s JOIN words w USING(word_id)
            LEFT JOIN concepts c ON c.concept_id = s.concept_id
            LEFT JOIN stage_status st ON st.entity='sense' AND st.entity_id=s.sense_id AND st.stage='content'
            WHERE w.lang=? ORDER BY w.lemma, s.commonness, s.sense_id""", (target,)).fetchall()
    out, skipped = [], {"inactive_word": 0, "content_not_done": 0, "missing_text": 0, "no_native": 0,
                        "content_skip": 0, "level_excluded": 0, "no_concept": 0}
    for r in rows:
        if not r["active"]:
            skipped["inactive_word"] += 1
        elif r["lemma"].lower() in skip:
            skipped["content_skip"] += 1
        elif r["cefr"] not in levels:
            skipped["level_excluded"] += 1
        elif r["content_status"] != "done":
            skipped["content_not_done"] += 1
        elif r["concept_key"] is None:
            skipped["no_concept"] += 1
        else:
            sid = r["sense_id"]
            if not (conn.execute("SELECT 1 FROM definitions WHERE sense_id=? AND lang=?", (sid, target)).fetchone()
                    and conn.execute("SELECT 1 FROM examples WHERE sense_id=? AND lang=?", (sid, target)).fetchone()):
                skipped["missing_text"] += 1
            elif not any(conn.execute("SELECT 1 FROM translations WHERE sense_id=? AND lang=? AND is_primary=1",
                                      (sid, n)).fetchone() for n in natives):
                skipped["no_native"] += 1
            else:
                out.append(r)
    return out, skipped


def write_target(cfg_t: Config, conn: sqlite3.Connection, out: sqlite3.Connection, registry: IdRegistry,
                 natives: list[str], levels: list[str]) -> dict:
    target = cfg_t.target_lang
    tlang = load_language(target, cfg_t.path("languages_dir"))
    senses, skipped = exportable(conn, target, natives, levels, tlang.content_skip)
    # ordinary words (not German nouns): tidy_definition lower-cases a definition that starts with one
    known: set[str] = set()
    nouns: set[str] = set()     # decision 74: a noun form keeps its capital even if it is also an ordinary word's form
    function_words: set[str] = set()   # ours, neither noun nor verb ("etwas", "ein"): never a noun at the start
    for lemma, pos_list in conn.execute("SELECT lemma, pos_list FROM words WHERE lang=?", (target,)):
        if tlang.nouns_capitalized and lemma[:1].isupper():
            nouns |= {f.lower() for f in morph.forms(target, lemma, "noun")}
            continue
        known |= {f.lower() for f in morph.forms(target, lemma, None)}
        if not {p.get("pos") for p in json.loads(pos_list or "[]")} & {"noun", "verb"}:
            function_words.add(lemma.lower())
    if tlang.nouns_capitalized:   # nouns outside our list ("Essen und Trinken …", "Ausruf, mit dem …")
        nouns |= wikidata.nouns(target) - function_words
    st = {"senses": 0, "words": 0, "concepts": 0, "examples": 0, "translations": 0, "hints": 0,
          "hints_gives_away": 0, "cloze_missing": [], "skipped": skipped, "highlight_missing": 0,
          "not_on_wheel_other_reading": 0, "primary_promoted": [],
          # decision 90: native definition + example per native; missing / stale (source changed) / flagged by the
          # generator and not yet reviewed are left out and counted
          "native": {n: {"written": 0, "missing": 0, "stale": 0, "flagged": 0, "highlight_missing": 0,
                         "cloze_missing": 0} for n in natives}}
    has_native = bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='native_content'").fetchone())

    by_word: dict[int, list[sqlite3.Row]] = {}
    for r in senses:
        by_word.setdefault(r["word_id"], []).append(r)
    word_ids: dict[int, int] = {}
    concept_ids: dict[str, int] = {}
    for rs in by_word.values():
        lemma = rs[0]["lemma"]
        ordered = sorted(rs, key=lambda r: (r["commonness"] if r["commonness"] is not None else 99, r["sense_id"]))
        play, wheel_pos = tlang.word_play(lemma, [r["pos"] for r in ordered], cfg_t.word_min_len, cfg_t.word_max_len)
        extra = json.loads(rs[0]["word_extra"] or "{}") if rs[0]["word_extra"] else {}
        wid = registry.get("word", f"{target}:{lemma}")
        out.execute("INSERT INTO words(word_id, lang, lemma, play_form, freq_rank) VALUES (?,?,?,?,?)",
                    (wid, target, lemma, play, extra.get("freq_rank")))
        word_ids[rs[0]["word_id"]] = wid
        st["words"] += 1
        for r in rs:
            ck = r["concept_key"]
            if ck not in concept_ids:
                cid = registry.get("concept", ck)
                if not out.execute("SELECT 1 FROM concepts WHERE concept_id=?", (cid,)).fetchone():
                    out.execute("INSERT INTO concepts(concept_id, concept_key, gloss_en, ili) VALUES (?,?,?,?)",
                                (cid, ck, r["gloss_en"], r["ili"]))
                    st["concepts"] += 1
                concept_ids[ck] = cid
            sense_nat = f"{target}:{lemma}:{r['sense_key']}"
            sid_out = registry.get("sense", sense_nat)
            ge = bool(r["game_eligible"]) and play is not None and r["pos"] in wheel_pos
            if bool(r["game_eligible"]) and play is not None and r["pos"] not in wheel_pos:
                st["not_on_wheel_other_reading"] += 1      # tr kaymak: the verb sense when the wheel shows KAYMAK
            grammar = r["grammar"] if "grammar" in r.keys() else None
            out.execute(
                """INSERT INTO senses(sense_id, word_id, concept_id, sense_key, pos, cefr, game_eligible, commonness,
                     grammar, status) VALUES (?,?,?,?,?,?,?,?,?,'active')""",
                (sid_out, wid, concept_ids[ck], r["sense_key"], r["pos"], r["cefr"], int(ge), r["commonness"], grammar))
            st["senses"] += 1

            sid = r["sense_id"]
            d = checks.tidy_definition(conn.execute(
                "SELECT text FROM definitions WHERE sense_id=? AND lang=?", (sid, target)).fetchone()[0], known, nouns)
            out.execute("INSERT INTO definitions(sense_id, lang, text) VALUES (?,?,?)", (sid_out, target, d))
            ex = conn.execute("SELECT * FROM examples WHERE sense_id=? AND lang=? ORDER BY example_id",
                              (sid, target)).fetchall()
            for rank, e in enumerate(ex, start=1):
                a = e["highlight_start"] if "highlight_start" in e.keys() else None
                b = e["highlight_end"] if "highlight_end" in e.keys() else None
                if a is None:
                    span = hints.highlight_span(e["text"], target, lemma, e["form_used"])
                    a, b = span if span else (None, None)
                if a is None:
                    st["highlight_missing"] += 1
                eid = registry.get("example", f"{sense_nat}#{rank}")
                out.execute("INSERT INTO examples(example_id, sense_id, lang, rank, text, highlight_start, highlight_end) "
                            "VALUES (?,?,?,?,?,?,?)", (eid, sid_out, target, rank, e["text"], a, b))
                st["examples"] += 1

            hint_rows = [(sid_out, "definition", target, d, int(hints.definition_gives_away(d, target, lemma)))]
            for n in natives:
                trs = [t for (t,) in conn.execute(
                    "SELECT text FROM translations WHERE sense_id=? AND lang=? ORDER BY is_primary DESC, rowid", (sid, n))]
                for rank, t in enumerate(trs, start=1):
                    out.execute("INSERT INTO translations(sense_id, native_lang, rank, text) VALUES (?,?,?,?)",
                                (sid_out, n, rank, t))
                    st["translations"] += 1
                if trs:
                    hint_rows.append((sid_out, "translation", n, trs[0], int(hints.translation_gives_away(trs[0], lemma))))
            cz = hints.cloze(ex[0]["text"], target, lemma, ex[0]["form_used"]) if ex else None
            spans = {(sid_out, target): hints.word_spans(ex[0]["text"], target, lemma, ex[0]["form_used"]) if ex else []}
            if cz:
                hint_rows.append((sid_out, "cloze", target, cz, int(hints.cloze_gives_away(cz, target, lemma))))
            else:
                st["cloze_missing"].append(sense_nat)
            for n in natives:
                hint_rows += write_native(conn, out, st["native"][n], r, sid_out, target, n, lemma, has_native, spans)
            out.executemany("INSERT INTO hints VALUES (?,?,?,?,?)", hint_rows)
            write_gives_away(out, hint_rows, spans)
            st["hints"] += len(hint_rows)
            st["hints_gives_away"] += sum(x[4] for x in hint_rows)
    return st


def write_native(conn: sqlite3.Connection, out: sqlite3.Connection, st: dict, r: sqlite3.Row, sid_out: int,
                 target: str, n: str, lemma: str, has_native: bool, spans_out: dict | None = None) -> list[tuple]:
    """Decision 90: the native definition and example of one sense, if current and not flagged; their hint rows.
    spans_out: gets the blanked ranges of the native example (decision 99)."""
    sid = r["sense_id"]
    if not native_text.native_translations(conn, sid, n):
        return []
    nc = native_text.current(conn, sid, target, n) if has_native else None
    if nc is None:
        old = has_native and conn.execute("SELECT 1 FROM native_content WHERE sense_id=? AND lang=?", (sid, n)).fetchone()
        st["stale" if old else "missing"] += 1
        return []
    if nc["flag"]:
        st["flagged"] += 1
        return []
    trs = native_text.native_translations(conn, sid, n)
    d = native_text.tidy(nc["definition"], n)
    out.execute("INSERT INTO definitions(sense_id, lang, text) VALUES (?,?,?)", (sid_out, n, d))
    # decision 96: the full sentence stays in examples (highlight on the equivalent); the hint is it blanked out
    spans = native_text.cloze_spans(nc["example"], n, trs, nc["form_used"])
    if spans_out is not None:
        spans_out[(sid_out, n)] = spans
    span = (spans[0][0], spans[-1][1]) if spans else None
    if span is None:
        st["highlight_missing"] += 1
    out.execute("INSERT INTO examples(example_id, sense_id, lang, rank, text, highlight_start, highlight_end) "
                "VALUES (?,?,?,1,?,?,?)", (native_text.native_example_id(sid_out, n), sid_out, n, nc["example"],
                                           *(span or (None, None))))
    st["written"] += 1
    rows = [(sid_out, "native_definition", n, d,
             int(any(len(t) >= 4 and hints.translation_gives_away(t, lemma) for t in checks.tokens(d))))]
    cz = native_text.cloze_text(nc["example"], n, trs, nc["form_used"])
    if cz:
        term = native_text.example_term(nc["example"], n, trs, nc["form_used"])
        rows.append((sid_out, "native_cloze", n, cz, int(bool(term) and hints.cloze_gives_away(cz, n, term))))
    else:
        st["cloze_missing"] += 1
    return rows


ATTRIBUTION_FIELDS = ("source", "name", "url", "license", "citation")


def run_export_multi(cfg: Config) -> int:
    ecfg = cfg.raw.get("export", {})
    targets: dict = ecfg["targets"]
    # 2026-10-29: an export under a Python without zeyrek fell back to the rough Turkish rule ("uçak" a form of
    # uçmak) and changed 17 cloze / gives_away hints; the analyser is required (.venv has it)
    uses_tr = "tr" in targets or any("tr" in (tc.get("natives") or []) for tc in targets.values())
    from wabeely.morph import tr as tr_morph   # noqa: PLC0415
    if uses_tr and tr_morph._analyzer() is None and not os.environ.get("WABEELY_ALLOW_NO_ZEYREK"):  # noqa: SLF001
        print("HATA: Türkçe çözümleyici (zeyrek) yüklenemedi; export kaba kurala düşer ve ipuçları bozulur. "
              ".venv\\Scripts\\activate ile çalıştır (test için: WABEELY_ALLOW_NO_ZEYREK=1).")
        return 1
    out_path = Path(cfg.path("content_db"))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    reg_path = Path(cfg.raw["paths"].get("id_registry", "data/id_registry.tsv"))
    registry = IdRegistry(reg_path if reg_path.is_absolute() else cfg.root / reg_path)
    tmp = out_path.with_suffix(".tmp.db")
    tmp.unlink(missing_ok=True)
    out = sqlite3.connect(str(tmp))
    out.executescript(multi_schema())
    all_stats: dict[str, dict] = {}
    langs_seen: dict[str, dict] = {}
    used_natives: dict[str, list[str]] = {}
    with out:
        for ht, text_lang, order, strength in hints.HINT_TYPES:     # hints reference them
            out.execute("INSERT INTO hint_types VALUES (?,?,?,?)", (ht, text_lang, order, strength))
        # languages first (words / translations reference them); flags are set at the end
        codes = list(dict.fromkeys([*targets, *(n for tc in targets.values() for n in (tc.get("natives") or []))]))
        for code in codes:
            lp = load_language(code, cfg.path("languages_dir"))
            out.execute("INSERT INTO languages VALUES (?,?,?,?,0,0)", (code, lp.name, lp.name_en, lp.alphabet))
        for target, tc in targets.items():
            cfg_t = target_config(cfg, target)
            natives = list(tc.get("natives") or cfg_t.native_langs)
            for n in natives:
                if not out.execute("SELECT 1 FROM languages WHERE code=?", (n,)).fetchone():
                    lp = load_language(n, cfg.path("languages_dir"))
                    out.execute("INSERT INTO languages VALUES (?,?,?,?,0,0)", (n, lp.name, lp.name_en, lp.alphabet))
            levels = list(tc.get("levels") or LEVELS)
            path = cfg_t.path("pipeline_db")
            if not Path(path).exists():
                print(f"  {target}: {path} yok, atlandı")
                continue
            conn = sqlite3.connect(f"file:{Path(path).as_posix()}?mode=ro", uri=True)   # read only: runs may be writing
            conn.row_factory = sqlite3.Row
            try:
                all_stats[target] = write_target(cfg_t, conn, out, registry, natives, levels)
            finally:
                conn.close()
            used_natives[target] = natives
            langs_seen.setdefault(target, {"target": True, "native": False})["target"] = True
            for n in natives:
                langs_seen.setdefault(n, {"target": False, "native": False})["native"] = True
        # system -----------------------------------------------------------------------------------------
        for (code,) in out.execute("SELECT code FROM languages").fetchall():
            is_native = bool(out.execute("SELECT 1 FROM translations WHERE native_lang=? LIMIT 1", (code,)).fetchone())
            is_target = bool(out.execute("SELECT 1 FROM words WHERE lang=? LIMIT 1", (code,)).fetchone())
            out.execute("UPDATE languages SET is_target=?, is_native=? WHERE code=?", (int(is_target), int(is_native), code))
        out.execute("DELETE FROM languages WHERE is_target=0 AND is_native=0")
        # decision 76: languages without data yet are listed as "coming soon" (is_target=0, is_native=0), last
        upcoming = []
        for code in ecfg.get("upcoming") or []:
            if out.execute("SELECT 1 FROM languages WHERE code=?", (code,)).fetchone():
                print(f"  upcoming {code}: verisi var, gerçek dil olarak kaldı")
                continue
            lp = load_language(code, cfg.path("languages_dir"))
            out.execute("INSERT INTO languages VALUES (?,?,?,?,0,0)", (code, lp.name, lp.name_en, lp.alphabet))
            upcoming.append(code)
        for a in ecfg.get("attributions") or []:
            out.execute("INSERT INTO attributions VALUES (?,?,?,?,?)", tuple(a.get(k) for k in ATTRIBUTION_FIELDS))
        cj = cfg.root / "data" / "raw" / "cefrj" / "cefrj-vocabulary-profile-1.5.csv"
        if "en" in targets and cj.exists():
            m = read_source_meta(cj)
            out.execute("INSERT OR REPLACE INTO attributions VALUES (?,?,?,?,?)",
                        ("cefrj", m.get("name"), m.get("url"), m.get("license"), m.get("citation")))
        out.execute("INSERT OR REPLACE INTO attributions VALUES (?,?,?,?,?)",
                    ("wabeely", "Wabeely content pipeline", None, None,
                     "Senses, definitions, example sentences, translations and hints were written for Wabeely "
                     "(two independent AI models + arbiter + Claude review); no dictionary text was copied."))
        # pairs: the levels each target × native pair really has (the app can also query them)
        pairs = []
        for target, natives_t in used_natives.items():
            for n in natives_t:
                rows = out.execute("""SELECT s.cefr, COUNT(*) FROM senses s JOIN words w USING(word_id)
                                      WHERE w.lang=? AND s.status='active' AND EXISTS (SELECT 1 FROM translations t
                                      WHERE t.sense_id=s.sense_id AND t.native_lang=?) GROUP BY s.cefr""", (target, n)).fetchall()
                lv = {c: k for c, k in rows}
                if lv:
                    pairs.append({"target": target, "native": n, "levels": [x for x in LEVELS if x in lv],
                                  "senses": {x: lv[x] for x in LEVELS if x in lv}})
        totals = {k: sum(s[k] for s in all_stats.values()) for k in ("words", "senses", "concepts", "examples",
                                                                    "translations", "hints")}
        meta = {
            "content_schema_version": CONTENT_SCHEMA_VERSION,
            "content_version": str(ecfg.get("content_version", "dev")),
            "built_at": _now(),
            "target_lang": ",".join(t for t in targets if t in all_stats),   # several targets (decision 65)
            "target_langs": json.dumps([t for t in targets if t in all_stats]),
            "native_langs": json.dumps(sorted({p["native"] for p in pairs})),
            "upcoming_langs": json.dumps(upcoming),
            "pairs": json.dumps(pairs, ensure_ascii=False),
            "prompt_versions": json.dumps({t: target_config(cfg, t).raw.get("prompts", {}) for t in all_stats}, sort_keys=True),
            "models": json.dumps({k: v.get("model") for k, v in cfg.raw.get("providers", {}).items()}, sort_keys=True),
            "counts": json.dumps(totals, sort_keys=True),
        }
        out.executemany("INSERT INTO meta VALUES (?,?)", sorted(meta.items()))
    fk = out.execute("PRAGMA foreign_key_check").fetchall()
    ic = out.execute("PRAGMA integrity_check").fetchone()[0]
    out.close()
    if not totals["senses"]:
        tmp.unlink(missing_ok=True)
        print("Dışa aktarılacak onaylı anlam yok. content.db yazılmadı.")
        return 2
    if fk or ic != "ok":
        print(f"HATA: bütünlük kontrolü geçmedi (fk: {len(fk)}, integrity: {ic}). Dosya: {tmp}")
        return 1
    from wabeely.puzzle.stage import apply_frozen_puzzles_multi
    pz = apply_frozen_puzzles_multi(cfg, tmp, list(all_stats))
    if any(r["integrity"] != "ok" or r["fk_problems"] for r in pz.values()):
        print(f"HATA: bulmacalar yazılınca bütünlük bozuldu ({pz}). Dosya: {tmp}")
        return 1
    c = sqlite3.connect(str(tmp))
    c.execute("VACUUM")
    c.close()
    os.replace(tmp, out_path)
    registry.save()
    summary = out_path.with_name("content_summary.txt")
    merged = {**{k: totals[k] for k in totals}, "hints_gives_away": sum(s["hints_gives_away"] for s in all_stats.values()),
              "cloze_missing": [x for s in all_stats.values() for x in s["cloze_missing"]],
              "skipped": {k: sum(s["skipped"].get(k, 0) for s in all_stats.values())
                          for k in ("content_not_done", "missing_text", "content_skip", "level_excluded")},
              "primary_promoted": []}
    write_summary(out_path, summary, merged)
    with open(summary, "a", encoding="utf-8") as f:
        f.write("\nÇiftler (meta.pairs):\n")
        for p in pairs:
            f.write(f"  {p['native']} → {p['target']}: " + ", ".join(f"{k} {v}" for k, v in p["senses"].items()) + "\n")
        f.write("\nAna dilde tanım + örnek (karar 90; yayın öncesi eksik, eskimiş ve işaretli 0 olmalı):\n")
        for t, s in all_stats.items():
            for n, v in s["native"].items():
                f.write(f"  {n} → {t}: yazılan {v['written']}, eksik {v['missing']}, eskimiş {v['stale']}, "
                        f"işaretli {v['flagged']}, vurgu yok {v['highlight_missing']}, "
                        f"boşluklu cümle yok {v['cloze_missing']}\n")
    rel = lambda p: p.relative_to(cfg.root) if p.is_relative_to(cfg.root) else p  # noqa: E731
    print(f"content.db yazıldı: {rel(out_path)} (sürüm {meta['content_version']})")
    for t, s in all_stats.items():
        sk = s["skipped"]
        print(f"  [{t}] kelime {s['words']}, anlam {s['senses']}, örnek {s['examples']}, çeviri {s['translations']}, "
              f"ipucu {s['hints']} (ele veren {s['hints_gives_away']}); dışarıda: pasif kelime {sk['inactive_word']}, "
              f"içerik bitmemiş {sk['content_not_done']}, eksik metin {sk['missing_text']}, ana dil yok {sk['no_native']}, "
              f"seviye dışı {sk['level_excluded']}; vurgu yok {s['highlight_missing']}, boşluklu cümle yok {len(s['cloze_missing'])}")
    for t, s in all_stats.items():
        nat = s["native"]
        print(f"  [{t}] ana dilde tanım+örnek: " + "; ".join(
            f"{n} yazılan {v['written']}, eksik {v['missing']}, eskimiş {v['stale']}, işaretli {v['flagged']}"
            + (f", vurgu yok {v['highlight_missing']}" if v["highlight_missing"] else "")
            + (f", boşluklu cümle yok {v['cloze_missing']}" if v["cloze_missing"] else "") for n, v in nat.items()))
    for p in pairs:
        print(f"  çift {p['native']}→{p['target']}: {p['senses']}")
    for lang, r in pz.items():
        print(f"  bulmaca [{lang}]: {r['written']} (data/puzzles/{lang}.json), atlanan {len(r['skipped'])}")
    print(f"  bütünlük: integrity={ic}, foreign_key_check={len(fk)}; yeni ID: {registry.new}")
    return 0
