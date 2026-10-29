"""dist/content.db'yi uygulama reposuna kopyalar (vocbee-app/assets/db/content.db).

    python tools/publish_to_app.py                 # varsayılan: ../vocbee-app
    python tools/publish_to_app.py D:/kod/vocbee-app
    python tools/publish_to_app.py --dev           # dist/content_dev.db → assets/db/content_dev.db (test verisi, karar 57)

Önce bütünlük kontrolü yapar, sürümü (meta.content_version) ve sayıları yazar. Kopya inceltilir (karar 99): uygulamanın
okumadığı tablo ve sütunlar atılır, VACUUM çalışır. Uygulama bu ham dosyayı kendi aracıyla content.db.gz olarak
paketler (vocbee-app: dart run tool/pack_content_db.dart); paketlemek ve commit uygulama tarafında.
"""
import shutil, sqlite3, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def info(p):
    c = sqlite3.connect(f"file:{p.as_posix()}?mode=ro", uri=True)
    ok = c.execute("PRAGMA integrity_check").fetchone()[0]
    ver = (c.execute("SELECT value FROM meta WHERE key='content_version'").fetchone() or ["?"])[0]
    built = (c.execute("SELECT value FROM meta WHERE key='built_at'").fetchone() or ["?"])[0]
    n = {t: c.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in ("words", "senses", "translations", "puzzles")}
    c.close()
    return ok, ver, built, n

# Karar 99: uygulamanın okumadığı şeyler yalnız uygulamaya giden kopyadan atılır (dist/content.db tam kalır; inceleme
# araçları sense_key ve concepts kullanır). Uygulama ajanının ölçümü (2026-10-29): okunmayanlar concepts, senses
# concept_id / sense_key / game_eligible, puzzles.quality ve boş üç tablo; commonness okunur (bonus kelimeler,
# eşleştirme sırası). Uygulama ipuçlarını definitions / examples (highlights) / translations ve onların gives_away
# sütunlarından kendisi üretir: hints ve hint_types da atılır.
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
SLIM_VERSION = "2"   # meta.app_copy: a copy made with an older rule set is made again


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
    if "quality" in cols.get("puzzles", set()):
        c.execute("ALTER TABLE puzzles DROP COLUMN quality")
    c.execute("INSERT OR REPLACE INTO meta(key, value) VALUES ('app_copy', ?)", (SLIM_VERSION,))
    c.commit()
    bad = c.execute("PRAGMA foreign_key_check").fetchall()
    if bad:
        c.close()
        raise SystemExit(f"İnceltme sonrası foreign_key_check: {bad[:5]}")
    c.execute("VACUUM")
    c.close()


def main():
    args = [x for x in sys.argv[1:] if x != "--dev"]
    name = "content_dev.db" if "--dev" in sys.argv[1:] else "content.db"
    src = ROOT / "dist" / name
    app = Path(args[0]) if args else ROOT.parent / "vocbee-app"
    dst = app / "assets" / "db" / name

    if not src.exists():
        sys.exit(f"{src} yok. Önce: " + ("python tools/add_upcoming_langs.py" if name == "content_dev.db" else "python -m wabeely export"))
    if not (app / "CLAUDE.md").exists() and not (app / "pubspec.yaml").exists():
        sys.exit(f"{app} bir vocbee-app klasörüne benzemiyor. Yolu argüman olarak ver.")

    ok, ver, built, n = info(src)
    if ok != "ok":
        sys.exit(f"Bütünlük kontrolü başarısız: {ok}")
    if dst.exists():
        _, old_ver, old_built, old_n = info(dst)
        print(f"Uygulamadaki: {old_ver} ({old_built}) {old_n}")
        if old_built == built and old_ver == ver and is_slim(dst):
            print("Aynı export zaten uygulamada; kopyalanmadı.")
            sys.exit(0)
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".tmp")
    shutil.copyfile(src, tmp)
    before = tmp.stat().st_size
    slim(tmp)
    ok, _, _, n_tmp = info(tmp)
    if ok != "ok" or n_tmp != n:
        tmp.unlink()
        sys.exit(f"İnceltilmiş kopya bozuk ({ok}, {n_tmp} ≠ {n}); kopyalanmadı.")
    tmp.replace(dst)
    print(f"İnceltildi:   {before / 1048576:.1f} MB → {dst.stat().st_size / 1048576:.1f} MB "
          f"(hints, hint_types, concepts, kullanılmayan sütunlar, boş tablolar; VACUUM)")
    print(f"Kopyalandı:   {ver} ({built}) {n}")
    print(f"→ {dst}")
    print("Sonra uygulama reposunda: dart run tool/pack_content_db.dart, sonra commit")


if __name__ == "__main__":
    main()
