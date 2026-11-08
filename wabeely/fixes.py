"""`python -m wabeely apply-fixes <file.jsonl>` — apply reviewed corrections to the pipeline DB.

One JSON object per line (as written by the Claude review of the finished dataset):
  {"key": "<lemma>:<sense_key>", "field": "definition" | "example" | "translation" | "cefr" |
   "game_eligible" | "drop_sense" | "gender" | "pos", "new_value": "...", "form_used": "...", "alternatives": [...],
   "severity": "error" | "improvement", "reason": "...", "source": "claude_review"}
Native texts (decision 90): "definition_<lang>" / "example_<lang>" write the native definition / example (form_used =
the native equivalent as it appears in the sentence); "native_ok_<lang>" accepts both as they are and clears the
flag. Each stamps the texts with the current source fingerprint, so they go after the translation fixes of the file.

Every fix goes through the same deterministic checks as generated content (word family,
the word once in the example, American spelling, verb definitions with "to", Turkish
letters). A fix that fails is not applied and is listed with its problems. Applied and
rejected fixes are logged in `manual_fixes`; text rows get decided_by = <source>.
Re-running the same file is safe: fixes whose value is already in place are skipped.
After a `run --redo` of the same words, apply the file again (decision 55).
"pos" (decision 81) goes before the other fixes of the file, so that a "gender" fix for a sense that becomes a
noun in the same file passes; a sense that stops being a noun loses its gender."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from wabeely import checks, db, hints
from wabeely import native as native_text
from wabeely.config import Config
from wabeely.lang import COMMON_POS, load_language
from wabeely.stages.content import clean_alternatives, example_length_for

FIELDS = ("definition", "example", "translation", "cefr", "game_eligible", "drop_sense", "gender", "pos")


NATIVE_FIELDS = ("definition_", "example_", "native_ok_")


def _native_field(field: str) -> str | None:
    """definition_tr / example_tr / native_ok_tr → "tr" (decision 90); None for any other field."""
    for pre in NATIVE_FIELDS:
        if field.startswith(pre) and len(field) == len(pre) + 2:
            return field[len(pre):]
    return None


def _known_field(field: str) -> bool:
    """translation_<lang> (decision 69): a translation into one particular native language (translation_tr,
    translation_de); plain "translation" is the target's first native language."""
    return (field in FIELDS or (field.startswith("translation_") and len(field) == len("translation_xx"))
            or _native_field(field) is not None)


def _field_lang(field: str, default: str) -> str:
    return field.split("_", 1)[1] if field.startswith("translation_") else default


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _drop_sense(conn, sense_id: int, candidate_id: int | None, source: str) -> None:
    for t in ("definitions", "examples", "translations", "native_content"):
        conn.execute(f"DELETE FROM {t} WHERE sense_id=?", (sense_id,))
    conn.execute("DELETE FROM comparisons WHERE entity='sense' AND entity_id=?", (sense_id,))
    conn.execute("DELETE FROM review_queue WHERE entity='sense' AND entity_id=?", (sense_id,))
    conn.execute("DELETE FROM stage_status WHERE entity='sense' AND entity_id=?", (sense_id,))
    conn.execute("DELETE FROM senses WHERE sense_id=?", (sense_id,))
    if candidate_id is not None:
        conn.execute("UPDATE sense_candidates SET status='dropped', decided_by=? WHERE candidate_id=?",
                     (source, candidate_id))


def _form_used_ok(text: str, form_used: str, lemma: str, lang: str) -> bool:
    """Review fallback (2026-10-18): the analyser misses some inflected or multiword forms (kaşıkla, evladını,
    aynı fikirde olmadık, ihtiyacım olacak). Accept them when the reviewer's form_used is in the sentence and each
    of its words starts with a stem of the matching lemma word."""
    fu = checks.tokens(form_used)
    parts = checks.tokens(lemma)
    if not fu or len(fu) != len(parts) or " ".join(fu) not in " ".join(checks.tokens(text)):
        return False
    for f, l in zip(fu, parts):
        if f == l:
            continue
        if lang == "tr":
            from wabeely.morph import tr as tr_morph   # noqa: PLC0415
            cands = tr_morph.stems(l)
        else:
            cands = {l[:max(3, len(l) - 2)]}
        if not any(f.startswith(c) and len(f) - len(c) <= 8 for c in cands if len(c) >= 2):
            return False
    return True


def check_native_fix(conn, fix: dict, sense, lemma: str, target, nat) -> list[str]:
    f, v = fix["field"], (fix.get("new_value") or "").strip()
    sid = sense["sense_id"]
    if nat.code == target.code:
        return [f"{f}: the native language cannot be the target language; use the plain field"]
    trs = native_text.native_translations(conn, sid, nat.code)
    if not trs:
        return [f"no {nat.code} equivalent for this sense"]
    tdef = (conn.execute("SELECT text FROM definitions WHERE sense_id=? AND lang=?", (sid, target.code)).fetchone()
            or [""])[0]
    tex = (conn.execute("SELECT text FROM examples WHERE sense_id=? AND lang=? ORDER BY example_id",
                        (sid, target.code)).fetchone() or [""])[0]
    if f.startswith("definition_"):
        return native_text.check_native_definition(native_text.tidy(v, nat.code), native=nat, pos=sense["pos"],
                                              translations=trs, target_lemma=lemma, target_definition=tdef)
    if f.startswith("example_"):
        return native_text.check_native_example(v, native=nat, translations=trs, target_example=tex,
                                           form_used=fix.get("form_used"), length=example_length_for(nat))
    d = conn.execute("SELECT text FROM definitions WHERE sense_id=? AND lang=?", (sid, nat.code)).fetchone()
    e = conn.execute("SELECT text, form_used FROM examples WHERE sense_id=? AND lang=? ORDER BY example_id",
                     (sid, nat.code)).fetchone()
    if not (d and e):
        return [f"no {nat.code} definition and example to accept"]
    # native_ok_<lang>: the texts as they are must pass against the current source
    return (native_text.check_native_definition(d[0], native=nat, pos=sense["pos"], translations=trs,
                                                target_lemma=lemma, target_definition=tdef)
            + native_text.check_native_example(e[0], native=nat, translations=trs, target_example=tex,
                                               form_used=e[1], length=example_length_for(nat)))


def check_fix(fix: dict, sense, lemma: str, target, native, levels: list[str],
              sense_definition: str | None = None) -> list[str]:
    """Deterministic problems of one fix (empty list = OK)."""
    f, v = fix["field"], (fix.get("new_value") or "").strip()
    if f == "definition":
        return (checks.check_definition(v, lang=target.code, lemma=lemma)
                + checks.check_definition_form(v, pos=sense["pos"], profile=target)
                + checks.check_spelling(v, lang=target, lemma=lemma))
    if f == "example":
        lo, hi = example_length_for(target)   # Turkish 4–10 (decision 63), English 5–12
        p = (checks.check_example(v, lang=target.code, lemma=lemma, min_words=lo, max_words=hi)
             + checks.check_spelling(v, lang=target, lemma=lemma))
        if sense["pos"] == "conjunction":   # correlative conjunctions repeat: hem … hem, ne … ne, ha … ha
            p = [x for x in p if not x.startswith(f"example must contain the word '{lemma}' only once")]
        if _form_used_ok(v, fix.get("form_used") or "", lemma, target.code):
            p = [x for x in p if x != f"example must contain the word '{lemma}' (an inflected form is fine)"]
        if not p and hints.cloze(v, target.code, lemma, fix.get("form_used") or None) is None:
            p.append("no cloze could be made from the example")
        return p
    if f == "translation":
        return checks.check_translation(v, max_words=4, lang=native)
    if f.startswith("translation_"):
        return checks.check_translation(v, max_words=4, lang=load_language(_field_lang(f, "")))
    if f == "gender":
        if sense["pos"] != "noun":
            return ["gender is only for nouns"]
        return [] if v in ("m", "f", "n") else ["gender must be m, f or n"]
    if f == "pos":
        if v not in COMMON_POS or v == "unknown":
            return [f"pos must be one of {sorted(COMMON_POS - {'unknown'})}"]
        return checks.check_definition_form(sense_definition or "", pos=v, profile=target)
    if f == "cefr":
        return [] if v in levels else [f"cefr must be one of {levels}"]
    if f == "game_eligible":
        return [] if v.lower() in ("true", "false", "1", "0") else ["game_eligible must be true or false"]
    if f == "drop_sense":
        return []
    return [f"unknown field {f!r}"]


def apply_fixes(cfg: Config, path: str | Path, *, source_default: str = "claude_review") -> dict:
    conn = db.connect(cfg.path("pipeline_db"))
    target = load_language(cfg.target_lang, cfg.path("languages_dir"))
    native_code = cfg.native_langs[0]
    native = load_language(native_code, cfg.path("languages_dir"))
    levels = list(cfg.cefr_levels)
    stats = {"applied": 0, "skipped": 0, "rejected": 0, "not_found": 0}
    rejected: list[str] = []
    lines = [ln for ln in Path(path).read_text(encoding="utf-8").splitlines() if ln.strip()]
    # pos first (a gender fix needs the noun), native texts after the translations they contain (decision 90),
    # drops last (other fixes of the sense are not "not found")
    fixes = sorted((json.loads(ln) for ln in lines),
                   key=lambda x: (x.get("field") == "drop_sense", _native_field(x.get("field", "")) is not None,
                                  x.get("field") != "pos"))
    in_file = {(x.get("key"), x.get("field")) for x in fixes}
    for fix in fixes:
        key, field = fix.get("key", ""), fix.get("field", "")
        source = fix.get("source") or source_default
        lemma, _, sense_key = key.partition(":")
        sense = conn.execute(
            """SELECT s.* FROM senses s JOIN words w USING(word_id)
               WHERE w.lang=? AND w.lemma=? AND s.sense_key=?""", (cfg.target_lang, lemma, sense_key)).fetchone()

        def log(status: str, old=None, problems=None):
            conn.execute(
                """INSERT INTO manual_fixes(source, fix_key, field, old_value, new_value, severity, reason, status,
                     problems, applied_at) VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (source, key, field, None if old is None else json.dumps(old, ensure_ascii=False),
                 json.dumps({k: fix.get(k) for k in ("new_value", "form_used", "alternatives") if k in fix},
                            ensure_ascii=False),
                 fix.get("severity"), fix.get("reason"), status,
                 json.dumps(problems, ensure_ascii=False) if problems else None, _now()))

        if not _known_field(field):
            with conn:
                log("rejected", problems=[f"unknown field {field!r}"])
            stats["rejected"] += 1
            rejected.append(f"{key} [{field}]: unknown field")
            continue
        if sense is None:
            stats["not_found"] += 1
            if field != "drop_sense":
                rejected.append(f"{key} [{field}]: sense not found")
            continue
        sid = sense["sense_id"]
        cur_def = conn.execute("SELECT text FROM definitions WHERE sense_id=? AND lang=?",
                               (sid, cfg.target_lang)).fetchone()
        nlang = _native_field(field)
        nat = load_language(nlang, cfg.path("languages_dir")) if nlang else None
        problems = (check_native_fix(conn, fix, sense, lemma, target, nat) if nat
                    else check_fix(fix, sense, lemma, target, native, levels, cur_def and cur_def[0]))
        if nat and not problems and field[:len("native_ok_")] != "native_ok_":
            # one text alone may not stamp a stale partner as current: the other comes in the same file, or is current
            other = ("example_" if field.startswith("definition_") else "definition_") + nlang
            if (key, other) not in in_file and native_text.current(conn, sid, cfg.target_lang, nlang) is None:
                problems = [f"the {nlang} {other[:-3]} is stale or missing; fix both texts together "
                            f"(or accept the other with native_ok_{nlang})"]
        if problems:
            with conn:
                log("rejected", problems=problems)
            stats["rejected"] += 1
            rejected.append(f"{key} [{field}]: " + "; ".join(problems))
            continue
        v = (fix.get("new_value") or "").strip()
        with conn:
            if nat is not None:
                old = native_text.current(conn, sid, cfg.target_lang, nlang)
                # A changed source makes current() return None, but the old texts still
                # exist and must remain recoverable in the correction audit log.
                audit_old = old
                if audit_old is None:
                    previous_d = conn.execute('SELECT text FROM definitions WHERE sense_id=? AND lang=?',
                                              (sid, nlang)).fetchone()
                    previous_e = conn.execute('SELECT text, form_used FROM examples WHERE sense_id=? AND lang=? ORDER BY example_id',
                                              (sid, nlang)).fetchone()
                    if previous_d and previous_e:
                        audit_old = dict(definition=previous_d[0], example=previous_e[0], form_used=previous_e[1])
                if field.startswith("definition_"):
                    v = native_text.tidy(v, nlang)
                    if old and old["definition"] == v:
                        stats["skipped"] += 1
                        continue
                    native_text.record(conn, sid, cfg.target_lang, nlang, definition=v, example=None, form_used=None,
                                  decided_by=source, keep_flag=False)
                elif field.startswith("example_"):
                    if old and old["example"] == v:
                        stats["skipped"] += 1
                        continue
                    native_text.record(conn, sid, cfg.target_lang, nlang, definition=None, example=v,
                                  form_used=(fix.get("form_used") or "").strip() or None, decided_by=source)
                else:   # native_ok_<lang>
                    if old and not old["flag"]:
                        stats["skipped"] += 1
                        continue
                    native_text.record(conn, sid, cfg.target_lang, nlang, definition=None, example=None, form_used=None,
                                  decided_by=source)
                log("applied", audit_old)
            elif field == "definition":
                old = conn.execute("SELECT text FROM definitions WHERE sense_id=? AND lang=?",
                                   (sid, cfg.target_lang)).fetchone()
                if old and old[0] == v:
                    stats["skipped"] += 1
                    continue
                conn.execute("INSERT OR REPLACE INTO definitions(sense_id, lang, text, decided_by) VALUES (?,?,?,?)",
                             (sid, cfg.target_lang, v, source))
                log("applied", old and old[0])
            elif field == "example":
                old = conn.execute("SELECT text, form_used FROM examples WHERE sense_id=? AND lang=? ORDER BY example_id",
                                   (sid, cfg.target_lang)).fetchone()
                if old and old[0] == v:
                    stats["skipped"] += 1
                    continue
                conn.execute("DELETE FROM examples WHERE sense_id=? AND lang=?", (sid, cfg.target_lang))
                conn.execute("INSERT INTO examples(sense_id, lang, text, form_used, decided_by) VALUES (?,?,?,?,?)",
                             (sid, cfg.target_lang, v, (fix.get("form_used") or "").strip() or None, source))
                log("applied", old and {"text": old[0], "form_used": old[1]})
            elif field == "translation" or field.startswith("translation_"):
                lang = _field_lang(field, native_code)
                nat = native if lang == native_code else load_language(lang, cfg.path("languages_dir"))
                old = [r[0] for r in conn.execute(
                    "SELECT text FROM translations WHERE sense_id=? AND lang=? ORDER BY is_primary DESC, rowid",
                    (sid, lang))]
                alts = clean_alternatives(list(fix.get("alternatives") or []), v, nat)
                new = [v] + alts
                if old == new:
                    stats["skipped"] += 1
                    continue
                conn.execute("DELETE FROM translations WHERE sense_id=? AND lang=?", (sid, lang))
                for i, t in enumerate(new):
                    conn.execute("INSERT INTO translations(sense_id, lang, text, is_primary, decided_by) VALUES (?,?,?,?,?)",
                                 (sid, lang, t, int(i == 0), source))
                log("applied", old)
            elif field == "gender":
                cur = json.loads(sense["grammar"]) if sense["grammar"] else {}
                if cur.get("gender") == v:
                    stats["skipped"] += 1
                    continue
                conn.execute("UPDATE senses SET grammar=? WHERE sense_id=?", (json.dumps({**cur, "gender": v}), sid))
                log("applied", cur.get("gender"))
            elif field == "pos":
                if sense["pos"] == v:
                    stats["skipped"] += 1
                    continue
                conn.execute("UPDATE senses SET pos=? WHERE sense_id=?", (v, sid))
                if v != "noun" and sense["grammar"]:
                    conn.execute("UPDATE senses SET grammar=NULL WHERE sense_id=?", (sid,))
                log("applied", sense["pos"])
            elif field == "cefr":
                if sense["cefr"] == v:
                    stats["skipped"] += 1
                    continue
                conn.execute("UPDATE senses SET cefr=?, cefr_disputed=0 WHERE sense_id=?", (v, sid))
                log("applied", sense["cefr"])
            elif field == "game_eligible":
                ge = int(v.lower() in ("true", "1"))
                if sense["game_eligible"] == ge:
                    stats["skipped"] += 1
                    continue
                conn.execute("UPDATE senses SET game_eligible=? WHERE sense_id=?", (ge, sid))
                log("applied", sense["game_eligible"])
            elif field == "drop_sense":
                _drop_sense(conn, sid, sense["candidate_id"], source)
                log("applied", sense["gloss"])
        stats["applied"] += 1
    conn.close()
    stats["rejected_list"] = rejected
    return stats


def run_apply_fixes(cfg: Config, path: str) -> int:
    if not Path(path).exists():
        print(f"Dosya yok: {path}")
        return 2
    st = apply_fixes(cfg, path)
    print(f"Uygulandı: {st['applied']}, zaten aynıydı: {st['skipped']}, kontrolden geçemedi: {st['rejected']}, "
          f"anlam bulunamadı: {st['not_found']}")
    for line in st["rejected_list"][:50]:
        print("  - " + line)
    if len(st["rejected_list"]) > 50:
        print(f"  … {len(st['rejected_list']) - 50} tane daha (manual_fixes tablosunda)")
    print("Sonraki adım: python -m wabeely export")
    return 0
