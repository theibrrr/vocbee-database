"""dist/content.db'yi uygulama reposuna kopyalar (vocbee-app/assets/db/content.db).

    python tools/publish_to_app.py                 # varsayılan: ../vocbee-app
    python tools/publish_to_app.py D:/kod/vocbee-app
    python tools/publish_to_app.py --dev           # dist/content_dev.db → assets/db/content_dev.db (test verisi, karar 57)

Önce bütünlük kontrolü yapar, sürümü (meta.content_version) ve sayıları yazar.
Karar 90: DB'deki her ipucu tipi uygulamanın HintType enum'unda olmalı; yoksa kopyalamaz (eski uygulama
bilinmeyen tipte `HintType.values.byName` ile çöker).
Kopyaladıktan sonra uygulama reposunda commit etmeyi unutma.
"""
import re, shutil, sqlite3, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
args = [x for x in sys.argv[1:] if x != "--dev"]
name = "content_dev.db" if "--dev" in sys.argv[1:] else "content.db"
src = ROOT / "dist" / name
app = Path(args[0]) if args else ROOT.parent / "vocbee-app"
dst = app / "assets" / "db" / name

if not src.exists():
    sys.exit(f"{src} yok. Önce: " + ("python tools/add_upcoming_langs.py" if name == "content_dev.db" else "python -m wabeely export"))
if not (app / "CLAUDE.md").exists() and not (app / "pubspec.yaml").exists():
    sys.exit(f"{app} bir vocbee-app klasörüne benzemiyor. Yolu argüman olarak ver.")

def info(p):
    c = sqlite3.connect(f"file:{p.as_posix()}?mode=ro", uri=True)
    ok = c.execute("PRAGMA integrity_check").fetchone()[0]
    ver = (c.execute("SELECT value FROM meta WHERE key='content_version'").fetchone() or ["?"])[0]
    built = (c.execute("SELECT value FROM meta WHERE key='built_at'").fetchone() or ["?"])[0]
    n = {t: c.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in ("words", "senses", "translations", "puzzles")}
    c.close()
    return ok, ver, built, n

def app_hint_types(app):
    """HintType enum değerleri (lib/data/content/game_models.dart); bulunamazsa None."""
    f = app / "lib" / "data" / "content" / "game_models.dart"
    m = re.search(r"enum\s+HintType\s*\{([^}]*)\}", f.read_text(encoding="utf-8")) if f.exists() else None
    return {x.strip() for x in m.group(1).split(",") if x.strip()} if m else None


def camel(name):
    head, *rest = name.split("_")
    return head + "".join(w.capitalize() for w in rest)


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
    sys.exit(f"Uygulama şu ipucu tiplerini tanımıyor: {missing} (HintType: {sorted(known)}). "
             "Önce uygulamaya ekle (enum'un sonuna; hint_unlocks adımı type.index), sonra kopyala.")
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
