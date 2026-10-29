"""Karar 88: pipeline DB'sinde lemma düzeltmesi (API'siz). Eşleme dosyası data/lemma_renames/<dil>.tsv.

FR köprü adayları tireyi düşürmüştü (après midi, peut être), bazı lemmalar da yanlıştı (vacance → vacances,
lors → lors de). İçerik doğru olduğu için yeniden üretmek yerine yalnız adı düzeltir:
  1. sense_keys boşsa kelimenin adı değişir (words, lexemes); doluysa o anlamlar yeni bir kelimeye taşınır
     (vacance: tatil anlamı vacances'a geçer, boş kadro anlamı kalır).
  2. Yeni ad pipeline'da başka bir kelimede varsa (pilotun tireli ikizi; içeriği hiç onaylanmadı) o kelime emekliye
     ayrılır: lang = '<dil>~retired', kavram anahtarı 'retired:' önekli. Silinmez.
  3. Kavram anahtarları (fr.après midi.afternoon), manual_fixes.fix_key, data/id_registry.tsv anahtarları ve
     reports/claude_fixes_<dil>*.jsonl anahtarları da aynı adla yazılır; ID'ler korunur (dil henüz yayımlanmadı),
     sonraki run --redo + apply-fixes de eski düzeltmeleri bulur.
  4. game_length_ok yeni ada göre yeniden hesaplanır; örnek vurgusu yeni ad eskisini kapsıyorsa genişler
     ("un clin d'œil": clin → clin d'œil).
Sonra: python -m wabeely --target <dil> export, puzzles --force --lang <dil>.

Kullanım (repo kökünden): python tools/rename_lemmas.py --target fr [--dry-run]
"""
import argparse
import csv
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from wabeely import hints  # noqa: E402
from wabeely.config import load_config  # noqa: E402
from wabeely.ids import IdRegistry  # noqa: E402
from wabeely.ingest import fits_wheel  # noqa: E402
from wabeely.lang import load_language  # noqa: E402


def read_map(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        rows = (line for line in f if not line.startswith("#"))
        return [r for r in csv.DictReader(rows, delimiter="\t", quoting=csv.QUOTE_NONE)]


def retire(conn: sqlite3.Connection, lang: str, wid: int) -> None:
    conn.execute("UPDATE words SET lang = ? WHERE word_id = ?", (f"{lang}~retired", wid))
    conn.execute("UPDATE lexemes SET lang = ? WHERE word_id = ?", (f"{lang}~retired", wid))
    conn.execute("""UPDATE concepts SET concept_key = 'retired:' || concept_key
                    WHERE concept_id IN (SELECT concept_id FROM senses WHERE word_id = ?)""", (wid,))


def rename_word(conn: sqlite3.Connection, lang: str, old: str, new: str, sense_keys: list[str],
                keymap: dict[str, str], st: dict) -> None:
    row = conn.execute("SELECT * FROM words WHERE lang = ? AND lemma = ?", (lang, old)).fetchone()
    if row is None:
        raise SystemExit(f"{lang}:{old} pipeline'da yok")
    wid = row["word_id"]
    all_keys = [k for (k,) in conn.execute("SELECT sense_key FROM senses WHERE word_id = ?", (wid,))]
    moved = sense_keys or all_keys
    if set(moved) - set(all_keys):
        raise SystemExit(f"{lang}:{old}: anlam yok: {sorted(set(moved) - set(all_keys))}")
    twin = conn.execute("SELECT word_id FROM words WHERE lang = ? AND lemma = ?", (lang, new)).fetchone()
    if twin:
        retire(conn, lang, twin[0])
        st["retired"].append(new)
    if set(moved) == set(all_keys):
        conn.execute("UPDATE words SET lemma = ? WHERE word_id = ?", (new, wid))
        conn.execute("UPDATE lexemes SET lemma = ? WHERE word_id = ?", (new, wid))
        keymap[f"word\t{lang}:{old}"] = f"word\t{lang}:{new}"
    else:
        # split: the moved senses get a word (and a lexeme with its sources) of their own
        poss = {p for (p,) in conn.execute(
            f"SELECT DISTINCT pos FROM senses WHERE word_id = ? AND sense_key IN ({','.join('?' * len(moved))})",
            (wid, *moved))}
        pos_list = [p for p in json.loads(row["pos_list"] or "[]") if p.get("pos") in poss]
        cur = conn.execute(
            """INSERT INTO words(lang, lemma, source_cefr, pos_list, game_length_ok, created_at, extra)
               VALUES (?,?,?,?,?,?,?)""",
            (lang, new, row["source_cefr"], json.dumps(pos_list, ensure_ascii=False), row["game_length_ok"],
             row["created_at"], row["extra"]))
        new_wid = cur.lastrowid
        lex_map = {}
        for lx in conn.execute("SELECT * FROM lexemes WHERE word_id = ? AND pos IN (%s)" % ",".join("?" * len(poss)),
                               (wid, *poss)).fetchall():
            c = conn.execute(
                """INSERT INTO lexemes(word_id, lang, lemma, pos, source_cefr, variants, game_length_ok, created_at)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (new_wid, lang, new, lx["pos"], lx["source_cefr"], lx["variants"], lx["game_length_ok"],
                 lx["created_at"]))
            lex_map[lx["lexeme_id"]] = c.lastrowid
            conn.execute("""INSERT INTO lexeme_sources(lexeme_id, source, raw_headword, raw_pos, source_cefr)
                            SELECT ?, source, raw_headword, raw_pos, source_cefr FROM lexeme_sources
                            WHERE lexeme_id = ?""", (c.lastrowid, lx["lexeme_id"]))
        for sk in moved:
            s = conn.execute("SELECT sense_id, lexeme_id FROM senses WHERE word_id = ? AND sense_key = ?",
                             (wid, sk)).fetchone()
            conn.execute("UPDATE senses SET word_id = ?, lexeme_id = ? WHERE sense_id = ?",
                         (new_wid, lex_map.get(s["lexeme_id"]), s["sense_id"]))
            conn.execute("UPDATE sense_candidates SET word_id = ? WHERE word_id = ? AND sense_key = ?",
                         (new_wid, wid, sk))
        st["split"].append(f"{old} → {new} ({', '.join(moved)})")
    for sk in moved:
        conn.execute("UPDATE concepts SET concept_key = ? WHERE concept_key = ?",
                     (f"{lang}.{new}.{sk}", f"{lang}.{old}.{sk}"))
        conn.execute("UPDATE manual_fixes SET fix_key = ? WHERE fix_key = ?", (f"{new}:{sk}", f"{old}:{sk}"))
        keymap[f"sense\t{lang}:{old}:{sk}"] = f"sense\t{lang}:{new}:{sk}"
        keymap[f"concept\t{lang}.{old}.{sk}"] = f"concept\t{lang}.{new}.{sk}"
        keymap[f"example\t{lang}:{old}:{sk}#"] = f"example\t{lang}:{new}:{sk}#"   # prefix
        keymap[f"fix\t{old}:{sk}"] = f"fix\t{new}:{sk}"
    st["renamed"] += 1
    st["senses"] += len(moved)


def refresh_length(conn: sqlite3.Connection, lang_code: str, cfg, lemmas: set[str]) -> int:
    lang = load_language(lang_code)
    n = 0
    for wid, lemma, pos_list, old in conn.execute(
            f"SELECT word_id, lemma, pos_list, game_length_ok FROM words WHERE lang = ? "
            f"AND lemma IN ({','.join('?' * len(lemmas))})", (lang_code, *lemmas)).fetchall():
        new = int(fits_wheel(lang, lemma, {p["pos"] for p in json.loads(pos_list or "[]")}, cfg))
        if new != old:
            conn.execute("UPDATE words SET game_length_ok = ? WHERE word_id = ?", (new, wid))
            n += 1
        for lid, pos in conn.execute("SELECT lexeme_id, pos FROM lexemes WHERE word_id = ?", (wid,)).fetchall():
            conn.execute("UPDATE lexemes SET game_length_ok = ? WHERE lexeme_id = ?",
                         (int(fits_wheel(lang, lemma, {pos}, cfg)), lid))
    return n


def refresh_highlights(conn: sqlite3.Connection, lang: str, lemmas: set[str]) -> int:
    """The stored span marked the old lemma ("clin" in "un clin d'œil"); widen it when the new lemma covers it."""
    n = 0
    for eid, text, form, a, b, lemma in conn.execute(
            f"""SELECT e.example_id, e.text, e.form_used, e.highlight_start, e.highlight_end, w.lemma
                FROM examples e JOIN senses s USING(sense_id) JOIN words w USING(word_id)
                WHERE e.lang = ? AND w.lang = ? AND w.lemma IN ({','.join('?' * len(lemmas))})""",
            (lang, lang, *lemmas)).fetchall():
        span = hints.highlight_span(text, lang, lemma, None)
        if span and span != (a, b) and (a is None or (span[0] <= a and span[1] >= b)):
            conn.execute("UPDATE examples SET highlight_start = ?, highlight_end = ? WHERE example_id = ?",
                         (*span, eid))
            n += 1
    return n


def rename_registry(reg: IdRegistry, keymap: dict[str, str]) -> int:
    n = 0
    for (kind, key) in list(reg.ids):
        for old, new in keymap.items():
            ok, okey = old.split("\t", 1)
            if ok != kind:
                continue
            nkey = new.split("\t", 1)[1]
            if key == okey or (kind == "example" and key.startswith(okey)):
                target = (kind, nkey + key[len(okey):])
                if target in reg.ids:
                    raise SystemExit(f"registry'de zaten var: {target}")
                reg.ids[target] = reg.ids.pop((kind, key))
                n += 1
                break
    return n


def rename_reports(paths: list[Path], keymap: dict[str, str], dry_run: bool) -> dict[str, int]:
    fixes = {o.split("\t", 1)[1]: n.split("\t", 1)[1] for o, n in keymap.items() if o.startswith("fix\t")}
    out = {}
    for p in paths:
        lines = p.read_text(encoding="utf-8").splitlines()
        changed = 0
        for i, line in enumerate(lines):
            if not line.strip():
                continue
            d = json.loads(line)
            if d.get("key") in fixes:
                d["key"] = fixes[d["key"]]
                lines[i] = json.dumps(d, ensure_ascii=False)
                changed += 1
        if changed:
            out[p.name] = changed
            if not dry_run:
                p.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", required=True)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    lang = args.target
    cfg = load_config(ROOT / "config.yaml", root=ROOT, target=lang)
    rows = read_map(ROOT / "data" / "lemma_renames" / f"{lang}.tsv")
    conn = sqlite3.connect(cfg.path("pipeline_db"))
    conn.row_factory = sqlite3.Row
    st = {"renamed": 0, "senses": 0, "retired": [], "split": []}
    keymap: dict[str, str] = {}
    for r in rows:
        keys = [k for k in (r["sense_keys"] or "").split(",") if k]
        old_keys = {k for (k,) in conn.execute("SELECT s.sense_key FROM senses s JOIN words w USING(word_id) "
                                               "WHERE w.lang = ? AND w.lemma = ?", (lang, r["old"]))}
        if not old_keys or (keys and not old_keys & set(keys)):
            continue   # already applied
        rename_word(conn, lang, r["old"], r["new"], keys, keymap, st)
    st["length_changed"] = refresh_length(conn, lang, cfg, {r["new"] for r in rows} | {r["old"] for r in rows})
    st["highlights_widened"] = refresh_highlights(conn, lang, {r["new"] for r in rows})
    reg_path = Path(cfg.raw["paths"].get("id_registry", "data/id_registry.tsv"))
    reg = IdRegistry(reg_path if reg_path.is_absolute() else ROOT / reg_path)
    st["registry_keys"] = rename_registry(reg, keymap)
    reports = sorted({*(ROOT / "reports").glob(f"claude_fixes_{lang}_*.jsonl"),
                      *(ROOT / "reports").glob(f"claude_fixes_{lang}.jsonl")})
    st["reports"] = rename_reports(reports, keymap, args.dry_run)
    if args.dry_run:
        conn.rollback()
    else:
        conn.commit()
        reg.save()
    for k, v in st.items():
        print(f"  {k}: {v}")
    print("  (dry-run: hiçbir şey yazılmadı)" if args.dry_run else
          f"  sonra: python -m wabeely --target {lang} export && python -m wabeely puzzles --force --lang {lang}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
