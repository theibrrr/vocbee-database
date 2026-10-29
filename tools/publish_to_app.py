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
        if old_built == built and old_ver == ver:
            print("Aynı export zaten uygulamada; kopyalanmadı.")
            sys.exit(0)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    print(f"Kopyalandı:   {ver} ({built}) {n}")
    print(f"→ {dst}")
    print(f'Sonra uygulama reposunda: git add assets/db/{name} && git commit -m "{name} {ver} ({built})"')


if __name__ == "__main__":
    main()
