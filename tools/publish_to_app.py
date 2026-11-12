"""dist/content.db'yi uygulama reposuna kopyalar (vocbee-app/assets/db/content.db).

    python tools/publish_to_app.py                 # varsayılan: ../vocbee-app
    python tools/publish_to_app.py D:/kod/vocbee-app
    python tools/publish_to_app.py --dev           # dist/content_dev.db → assets/db/content_dev.db (test verisi, karar 57)

Önce bütünlük kontrolü yapar, sürümü (meta.content_version) ve sayıları yazar. Kopya inceltilir (karar 99): uygulamanın
okumadığı tablo, sütun ve indeksler atılır, VACUUM çalışır. Ardından data/app_blocklist.csv uygulanır (karar 120):
uygunsuz anlamlar, çeviriler ve örnekler yalnız bu kopyadan çıkar; dist/content.db ve pipeline DB'leri değişmez, filtre her
yayında yeniden uygulanır. Uygulama bu ham dosyayı kendi aracıyla content.db.gz olarak paketler
(vocbee-app: dart run tool/pack_content_db.dart); paketlemek ve commit uygulama tarafında.

KURAL: buraya yeni bir atılacak tablo/sütun/indeks eklemeden önce vocbee-app'in o veriyi okumadığından emin ol
(vocbee-app/test/data/content_schema_test.dart ve lib/data/content/*.dart). Uygulama yeni bir veri okumaya başlarsa bu
listeler güncellenir.
"""
import csv, hashlib, json, re, shutil, sqlite3, sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BLOCKLIST = ROOT / "data" / "app_blocklist.csv"


def info(p):
    c = sqlite3.connect(f"file:{p.as_posix()}?mode=ro", uri=True)
    ok = c.execute("PRAGMA integrity_check").fetchone()[0]
    meta = dict(c.execute("SELECT key, value FROM meta"))
    n = {t: c.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in ("words", "senses", "translations", "puzzles")}
    c.close()
    return ok, meta.get("content_version", "?"), meta.get("built_at", "?"), n, meta

# Karar 99: uygulamanın okumadığı şeyler yalnız uygulamaya giden kopyadan atılır (dist/content.db tam kalır; inceleme
# araçları sense_key ve concepts kullanır). Uygulama ajanının ölçümü (2026-10-29): okunmayanlar concepts, senses
# concept_id / sense_key / game_eligible, puzzles.quality ve boş üç tablo; commonness okunur (bonus kelimeler,
# eşleştirme sırası). Uygulama ipuçlarını definitions / examples (highlights) / translations ve onların gives_away
# sütunlarından kendisi üretir: hints ve hint_types da atılır.
# Karar 120 (2026-11-12): examples.highlight_start/end (vurgu highlights'tan okunur), puzzle_words.level_role ve iki
# indeks (idx_examples_sense, idx_puzzle_words_sense; birincil anahtar indeksleri aynı işi görür) da atılır.
SENSES_APP = """CREATE TABLE senses (
    sense_id   INTEGER PRIMARY KEY,
    word_id    INTEGER NOT NULL REFERENCES words(word_id),
    pos        TEXT NOT NULL,
    cefr       TEXT NOT NULL CHECK (cefr IN ('A1','A2','B1','B2','C1')),
    commonness REAL,
    grammar    TEXT,
    status     TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','retired'))
)"""
SENSES_KEEP = ["sense_id", "word_id", "pos", "cefr", "commonness", "grammar", "status"]
DROP_TABLES = ("hints", "hint_types", "example_translations", "curriculum_items", "curricula", "concepts")
DROP_COLUMNS = {"puzzles": ("quality",), "examples": ("highlight_start", "highlight_end"), "puzzle_words": ("level_role",)}
DROP_INDEXES = ("idx_examples_sense", "idx_puzzle_words_sense", "idx_senses_concept")
SLIM_VERSION = "3"   # meta.app_copy: a copy made with an older rule set is made again


def is_slim(p):
    c = sqlite3.connect(f"file:{p.as_posix()}?mode=ro", uri=True)
    row = c.execute("SELECT value FROM meta WHERE key='app_copy'").fetchone()
    c.close()
    return bool(row) and row[0] == SLIM_VERSION


def slim(p):
    c = sqlite3.connect(p)
    c.execute("PRAGMA foreign_keys=OFF")
    tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    cols = {t: {r[1] for r in c.execute(f"PRAGMA table_info({t})")} for t in tables}
    if "concept_id" in cols.get("senses", set()):
        # SQLite's recipe: new table, copy, drop the old one, rename (renaming the old one first would rewrite the
        # REFERENCES senses(...) of the other tables to the old name)
        c.execute(SENSES_APP.replace("CREATE TABLE senses", "CREATE TABLE senses_app"))
        c.execute(f"INSERT INTO senses_app ({', '.join(SENSES_KEEP)}) SELECT {', '.join(SENSES_KEEP)} FROM senses")
        c.execute("DROP TABLE senses")   # its indexes go with it
        c.execute("ALTER TABLE senses_app RENAME TO senses")
        c.execute("CREATE INDEX idx_senses_word ON senses(word_id)")
        c.execute("CREATE INDEX idx_senses_level ON senses(cefr, status)")
    for t in DROP_TABLES:
        if t in tables:
            c.execute(f"DROP TABLE {t}")
    for i in DROP_INDEXES:
        c.execute(f"DROP INDEX IF EXISTS {i}")
    for t, names in DROP_COLUMNS.items():
        for col in names:
            if col in cols.get(t, set()):
                c.execute(f"ALTER TABLE {t} DROP COLUMN {col}")
    c.execute("INSERT OR REPLACE INTO meta(key, value) VALUES ('app_copy', ?)", (SLIM_VERSION,))
    c.commit()
    bad = c.execute("PRAGMA foreign_key_check").fetchall()
    if bad:
        c.close()
        raise SystemExit(f"İnceltme sonrası foreign_key_check: {bad[:5]}")
    c.close()


def read_blocklist(path=BLOCKLIST):
    if not path.exists():
        return []
    return [r for r in csv.DictReader(path.open(encoding="utf-8")) if r.get("kind")]


def blocklist_hash(rows):
    return hashlib.sha256(json.dumps(rows, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]


def source_signature(ver, built, rows):
    """Same export + same slim rules + same blocklist → the app already has this copy."""
    return f"{ver}|{built}|slim{SLIM_VERSION}|{blocklist_hash(rows)}"


def apply_blocklist(c, rows):
    """Remove blocklisted senses / translations / examples from the app copy (decision 120). A puzzle whose grid holds
    a removed sense goes whole; a word left without senses goes with its bonus rows (the wheel would accept it as a
    bonus word otherwise). IDs never change. Every row is checked against the data first: a stale row stops the
    publish instead of silently removing something else. Returns a report."""
    rep = {"senses": Counter(), "translations": Counter(), "examples": Counter(), "puzzles": Counter(),
           "words": Counter(), "examples_of_removed_senses": 0}
    senses = []
    for r in rows:
        sid = int(r["sense_id"])
        row = c.execute("SELECT w.lemma, w.lang, s.cefr FROM senses s JOIN words w USING(word_id) WHERE s.sense_id=?",
                        (sid,)).fetchone()
        if not row or row[0] != r["lemma"] or row[1] != r["lang"]:
            raise SystemExit(f"app_blocklist.csv satırı veriyle uyuşmuyor: {r} (DB: {row})")
        if r["kind"] == "sense":
            senses.append((sid, row[1], row[2]))
        elif r["kind"] == "translation":
            cur = c.execute("DELETE FROM translations WHERE sense_id=? AND native_lang=? AND text=?",
                            (sid, r["text_lang"], r["text"]))
            if cur.rowcount != 1:
                raise SystemExit(f"app_blocklist.csv çevirisi bulunamadı: {r}")
            rep["translations"][(row[1], r["text_lang"])] += 1
        elif r["kind"] == "example":
            cur = c.execute("DELETE FROM examples WHERE sense_id=? AND lang=? AND text=?", (sid, r["text_lang"], r["text"]))
            if cur.rowcount != 1:
                raise SystemExit(f"app_blocklist.csv örneği bulunamadı: {r}")
            rep["examples"][(row[1], r["text_lang"])] += 1
        else:
            raise SystemExit(f"app_blocklist.csv: bilinmeyen kind {r['kind']!r}")
    # rank 1 must stay the primary translation / the example the app shows: close the gaps
    for sid, nl in c.execute("SELECT DISTINCT sense_id, native_lang FROM translations t WHERE NOT EXISTS "
                             "(SELECT 1 FROM translations x WHERE x.sense_id=t.sense_id AND x.native_lang=t.native_lang "
                             "AND x.rank=1)").fetchall():
        ranks = [x[0] for x in c.execute("SELECT rank FROM translations WHERE sense_id=? AND native_lang=? ORDER BY rank",
                                         (sid, nl))]
        for new, old in enumerate(ranks, 1):
            c.execute("UPDATE translations SET rank=? WHERE sense_id=? AND native_lang=? AND rank=?", (-new, sid, nl, old))
        c.execute("UPDATE translations SET rank=-rank WHERE sense_id=? AND native_lang=?", (sid, nl))
    if senses:
        ids = [s[0] for s in senses]
        marks = ",".join("?" * len(ids))
        for pid, lang, cefr in c.execute(f"SELECT DISTINCT p.puzzle_id, p.lang, p.cefr FROM puzzles p JOIN puzzle_words pw "
                                         f"USING(puzzle_id) WHERE pw.sense_id IN ({marks})", ids).fetchall():
            for t in ("puzzle_words", "puzzle_bonus_words", "puzzles"):
                c.execute(f"DELETE FROM {t} WHERE puzzle_id=?", (pid,))
            rep["puzzles"][(lang, cefr)] += 1
        rep["examples_of_removed_senses"] = c.execute(f"SELECT count(*) FROM examples WHERE sense_id IN ({marks})", ids).fetchone()[0]
        for t in ("definitions", "examples", "translations"):
            c.execute(f"DELETE FROM {t} WHERE sense_id IN ({marks})", ids)
        c.execute(f"DELETE FROM senses WHERE sense_id IN ({marks})", ids)
        for _, lang, cefr in senses:
            rep["senses"][(lang, cefr)] += 1
        for wid, lang in c.execute("SELECT word_id, lang FROM words w WHERE NOT EXISTS "
                                   "(SELECT 1 FROM senses s WHERE s.word_id=w.word_id)").fetchall():
            c.execute("DELETE FROM puzzle_bonus_words WHERE word_id=?", (wid,))
            c.execute("DELETE FROM words WHERE word_id=?", (wid,))
            rep["words"][lang] += 1
    return rep


def refresh_meta(c, src_meta, rows):
    """The app copy gets its own version (patch + 1 over the export), build time and counts."""
    ver = src_meta.get("content_version", "0.0.0")
    m = re.match(r"(\d+)\.(\d+)\.(\d+)(.*)", ver)
    app_ver = f"{m[1]}.{m[2]}.{int(m[3]) + 1}{m[4]}" if m else ver + "+app"
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    counts = json.loads(src_meta.get("counts", "{}"))
    for t in ("senses", "translations", "words", "puzzles", "examples"):
        counts[t] = c.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
    counts.pop("hints", None)
    counts.pop("concepts", None)
    pairs = json.loads(src_meta.get("pairs", "[]"))
    for p in pairs:
        p["senses"] = dict(c.execute("SELECT s.cefr, count(*) FROM senses s JOIN words w USING(word_id) "
                                     "WHERE w.lang=? AND s.status='active' AND EXISTS (SELECT 1 FROM translations t "
                                     "WHERE t.sense_id=s.sense_id AND t.native_lang=?) GROUP BY 1", (p["target"], p["native"])))
    new = {"content_version": app_ver, "built_at": now, "source_content_version": ver,
           "source_built_at": src_meta.get("built_at", "?"), "app_blocklist": f"{len(rows)} satır, {blocklist_hash(rows)}",
           "app_source": source_signature(ver, src_meta.get("built_at", "?"), rows),
           "counts": json.dumps(counts, ensure_ascii=False), "pairs": json.dumps(pairs, ensure_ascii=False)}
    c.executemany("INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)", new.items())
    return app_ver, now, pairs


def print_report(rep, pairs):
    def fmt(cnt):
        return ", ".join(f"{'/'.join(k) if isinstance(k, tuple) else k}: {v}" for k, v in sorted(cnt.items())) or "0"
    print(f"Filtre (data/app_blocklist.csv):")
    print(f"  anlam   {sum(rep['senses'].values())}  ({fmt(rep['senses'])})")
    print(f"  bulmaca {sum(rep['puzzles'].values())}  ({fmt(rep['puzzles'])})")
    print(f"  kelime  {sum(rep['words'].values())}  ({fmt(rep['words'])}; bütün anlamları gitti, bonuslarıyla birlikte)")
    print(f"  çeviri  {sum(rep['translations'].values())}  ({fmt(rep['translations'])})")
    print(f"  örnek   {sum(rep['examples'].values())} tek örnek ({fmt(rep['examples'])}) + çıkan anlamların "
          f"{rep['examples_of_removed_senses']} örneği")
    empty = [f"{p['target']}→{p['native']} {lv}" for p in pairs for lv in p["levels"] if not p["senses"].get(lv)]
    print(f"  boş kalan çift/seviye: {', '.join(empty) or 'yok'}")
    return empty


def make_app_copy(src, dst_tmp, rows):
    shutil.copyfile(src, dst_tmp)
    slim(dst_tmp)
    c = sqlite3.connect(dst_tmp)
    c.execute("PRAGMA foreign_keys=OFF")
    rep = apply_blocklist(c, rows)
    src_meta = dict(c.execute("SELECT key, value FROM meta"))
    ver, built, pairs = refresh_meta(c, src_meta, rows)
    c.commit()
    bad = c.execute("PRAGMA foreign_key_check").fetchall()
    c.close()
    if bad:
        raise SystemExit(f"Filtre sonrası foreign_key_check: {bad[:5]}")
    c = sqlite3.connect(dst_tmp)
    c.execute("VACUUM")
    c.close()
    return rep, ver, built, pairs


def main():
    args = [x for x in sys.argv[1:] if x != "--dev"]
    dev = "--dev" in sys.argv[1:]
    name = "content_dev.db" if dev else "content.db"
    src = ROOT / "dist" / name
    app = Path(args[0]) if args else ROOT.parent / "vocbee-app"
    dst = app / "assets" / "db" / name

    if not src.exists():
        sys.exit(f"{src} yok. Önce: " + ("python tools/add_upcoming_langs.py" if dev else "python -m wabeely export"))
    if not (app / "CLAUDE.md").exists() and not (app / "pubspec.yaml").exists():
        sys.exit(f"{app} bir vocbee-app klasörüne benzemiyor. Yolu argüman olarak ver.")

    ok, ver, built, n, _ = info(src)
    if ok != "ok":
        sys.exit(f"Bütünlük kontrolü başarısız: {ok}")
    rows = [] if dev else read_blocklist()
    if dst.exists():
        _, old_ver, old_built, old_n, old_meta = info(dst)
        print(f"Uygulamadaki: {old_ver} ({old_built}) {old_n}")
        if old_meta.get("app_source") == source_signature(ver, built, rows):
            print("Aynı export ve aynı filtre zaten uygulamada; kopyalanmadı.")
            sys.exit(0)
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".tmp")
    before = src.stat().st_size
    rep, app_ver, app_built, pairs = make_app_copy(src, tmp, rows)
    ok, _, _, n_tmp, _ = info(tmp)
    expect = dict(n, senses=n["senses"] - sum(rep["senses"].values()), words=n["words"] - sum(rep["words"].values()),
                  puzzles=n["puzzles"] - sum(rep["puzzles"].values()))
    if ok != "ok" or any(n_tmp[k] != expect[k] for k in ("words", "senses", "puzzles")):
        tmp.unlink()
        sys.exit(f"Uygulama kopyası bozuk ({ok}, {n_tmp} ≠ {expect}); kopyalanmadı.")
    empty = print_report(rep, pairs)
    if empty:
        tmp.unlink()
        sys.exit("Filtre bir çift/seviyeyi boşalttı; kopyalanmadı.")
    tmp.replace(dst)
    print(f"İnceltildi:   {before / 1048576:.1f} MB → {dst.stat().st_size / 1048576:.1f} MB "
          f"(okunmayan tablo/sütun/indeksler; VACUUM)")
    print(f"Kopyalandı:   {app_ver} ({app_built}), kaynak {ver} ({built}) {n_tmp}")
    print(f"→ {dst}")
    print("Sonra uygulama reposunda: dart run tool/pack_content_db.dart, sonra commit")


if __name__ == "__main__":
    main()
