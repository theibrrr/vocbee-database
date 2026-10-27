"""Builds the development content DB: the full content.db plus "upcoming" languages that have no data yet.

    python tools/add_upcoming_langs.py                      # dist/content.db + es, fr → dist/content_dev.db
    python tools/add_upcoming_langs.py --langs es fr --base X --out Y

The app shows a language whose row has is_target=0 and is_native=0 as "Coming soon" (not selectable), so the
language list stays data-driven (app rule 3). Rows come from languages/<code>.yaml. Base data is never changed;
only language rows and meta keys are added. Successor of tools/add_dev_samples.py (mini samples are gone).
"""
from __future__ import annotations

import argparse
import json
import shutil
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from wabeely.lang import load_language  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default=str(ROOT / "dist" / "content.db"))
    ap.add_argument("--out", default=str(ROOT / "dist" / "content_dev.db"))
    ap.add_argument("--langs", nargs="+", default=["es", "fr"])
    a = ap.parse_args()
    base, out = Path(a.base), Path(a.out)
    if base.resolve() == out.resolve():
        sys.exit("--out must differ from --base")
    tmp = out.with_suffix(".tmp.db")
    shutil.copyfile(base, tmp)
    db = sqlite3.connect(tmp)
    with db:
        added = []
        for code in a.langs:
            if db.execute("SELECT 1 FROM languages WHERE code = ?", (code,)).fetchone():
                print(f"  {code}: already in the base, left as is")
                continue
            lp = load_language(code, ROOT / "languages")
            db.execute("INSERT INTO languages VALUES (?,?,?,?,0,0)", (code, lp.name, lp.name_en, lp.alphabet))
            added.append(code)
        ver = db.execute("SELECT value FROM meta WHERE key = 'content_version'").fetchone()[0]
        meta = {
            "content_version": f"{ver}+upcoming",
            "dev": "true",
            "upcoming_langs": json.dumps(added),
            "dev_built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        for k, v in meta.items():
            db.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", (k, v))
    ok = db.execute("PRAGMA integrity_check").fetchone()[0]
    db.close()
    if ok != "ok":
        tmp.unlink()
        sys.exit(f"integrity_check: {ok}")
    tmp.replace(out)
    print(f"{out}: {meta['content_version']}, upcoming {added}")


if __name__ == "__main__":
    main()
