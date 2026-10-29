"""dist/content.db'yi uygulama reposuna kopyalar (vocbee-app/assets/db/content.db).

    python tools/publish_to_app.py                 # varsayılan: ../vocbee-app
    python tools/publish_to_app.py D:/kod/vocbee-app
    python tools/publish_to_app.py --dev           # dist/content_dev.db → assets/db/content_dev.db (test verisi, karar 57)

Önce bütünlük kontrolü yapar, sürümü (meta.content_version) ve sayıları yazar.
Karar 90: DB'deki her ipucu tipi uygulamanın HintType enum'unda olmalı. Eksik tip varsa: uygulama bilinmeyen
tipi atlıyorsa (vocbee-app 35ee0ab) uyarır ve kopyalar, atlamıyorsa (`HintType.values.byName` çöker) kopyalamaz.
Kopyaladıktan sonra uygulama reposunda commit etmeyi unutma.
"""
import re, shutil, sqlite3, sys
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
# concept_id / sense_key / commonness / game_eligible, puzzles.quality, hint_types.strength ve boş üç tablo.
# hints tablosu uygulama ipuçlarını kendisi üretene kadar kalır.
SENSES_APP = """CREATE TABLE senses (
    sense_id INTEGER PRIMARY KEY,
    word_id  INTEGER NOT NULL REFERENCES words(word_id),
    pos      TEXT NOT NULL,
    cefr     TEXT NOT NULL CHECK (cefr IN ('A1','A2','B1','B2','C1')),
    grammar  TEXT,
    status   TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','retired'))
)"""
DROP_TABLES = ("example_translations", "curriculum_items", "curricula")


def is_slim(p):
    c = sqlite3.connect(f"file:{p.as_posix()}?mode=ro", uri=True)
    has = c.execute("SELECT count(*) FROM sqlite_master WHERE type='table' AND name='concepts'").fetchone()[0]
    c.close()
    return not has


def slim(p):
    c = sqlite3.connect(p)
    c.execute("PRAGMA foreign_keys=OFF")
    tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    cols = {t: {r[1] for r in c.execute(f"PRAGMA table_info({t})")} for t in tables}
    if "concept_id" in cols.get("senses", set()):
        keep = ["sense_id", "word_id", "pos", "cefr", "grammar", "status"]
        # SQLite's recipe: new table, copy, drop the old one, rename (renaming the old one first would rewrite the
        # REFERENCES senses(...) of the other tables to the old name)
        c.execute(SENSES_APP.replace("CREATE TABLE senses", "CREATE TABLE senses_app"))
        c.execute(f"INSERT INTO senses_app ({', '.join(keep)}) SELECT {', '.join(keep)} FROM senses")
        c.execute("DROP TABLE senses")   # its indexes go with it
        c.execute("ALTER TABLE senses_app RENAME TO senses")
        c.execute("CREATE INDEX idx_senses_word ON senses(word_id)")
        c.execute("CREATE INDEX idx_senses_level ON senses(cefr, status)")
    for t in DROP_TABLES + ("concepts",):
        if t in tables:
            c.execute(f"DROP TABLE {t}")
    if "quality" in cols.get("puzzles", set()):
        c.execute("ALTER TABLE puzzles DROP COLUMN quality")
    if "strength" in cols.get("hint_types", set()):
        c.execute("ALTER TABLE hint_types DROP COLUMN strength")
    c.commit()
    bad = c.execute("PRAGMA foreign_key_check").fetchall()
    if bad:
        c.close()
        raise SystemExit(f"İnceltme sonrası foreign_key_check: {bad[:5]}")
    c.execute("VACUUM")
    c.close()


def app_hint_types(app):
    """HintType enum değerleri (lib/data/content/game_models.dart); bulunamazsa None. Gelişmiş enum'da
    değerler ilk ';' ya da '}' karakterine kadar; yorumlar atlanır."""
    f = app / "lib" / "data" / "content" / "game_models.dart"
    m = re.search(r"enum\s+HintType\s*\{([^;}]*)[;}]", f.read_text(encoding="utf-8")) if f.exists() else None
    if not m:
        return None
    body = re.sub(r"//[^\n]*", "", m.group(1))
    return {x.strip() for x in body.split(",") if x.strip()}


def app_skips_unknown_hints(app):
    """vocbee-app 35ee0ab: ipuçları `asNameMap` ile okunur, bilinmeyen tip atlanır; `byName` ise çöker."""
    f = app / "lib" / "data" / "content" / "game_content_repository.dart"
    src = f.read_text(encoding="utf-8") if f.exists() else ""
    return "asNameMap" in src or "fromDb(" in src


def camel(name):
    head, *rest = name.split("_")
    return head + "".join(w.capitalize() for w in rest)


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
    c = sqlite3.connect(f"file:{src.as_posix()}?mode=ro", uri=True)
    used = [r[0] for r in c.execute("SELECT DISTINCT hint_type FROM hints")]
    c.close()
    known = app_hint_types(app)
    if known is None:
        sys.exit("Uygulamada HintType enum'u bulunamadı (lib/data/content/game_models.dart); ipucu tipleri kontrol edilemedi.")
    missing = [t for t in used if t not in known and camel(t) not in known]
    if missing:
        msg = (f"Uygulama şu ipucu tiplerini tanımıyor: {missing} (HintType: {sorted(known)}); "
               "uygulamaya enum'un sonuna eklenmeli (hint_unlocks adımı type.index).")
        if not app_skips_unknown_hints(app):
            sys.exit(msg + " Uygulama bilinmeyen tipi atlamıyor (byName ile çöker); kopyalanmadı.")
        print("Uyarı: " + msg + " Uygulama bunları şimdilik atlıyor (görünmez, çökmez).")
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
          f"(concepts, kullanılmayan sütunlar, boş tablolar; VACUUM)")
    print(f"Kopyalandı:   {ver} ({built}) {n}")
    print(f"→ {dst}")
    print(f'Sonra uygulama reposunda: git add assets/db/{name} && git commit -m "{name} {ver} ({built})"')


if __name__ == "__main__":
    main()
