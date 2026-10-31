"""Dry-run frozen puzzle repair; --apply writes only after all languages succeed."""
import argparse
import json
import shutil
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from wabeely.config import load_config
from wabeely.puzzle.generate import load_frozen, rules_by_level
from wabeely.puzzle.repair import repair_frozen
from wabeely.puzzle.stage import blocklist_for, frozen_path


def main():
    ap = argparse.ArgumentParser(__doc__)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--allow-shortfall", action="store_true",
                    help="retire invalid grids even if not all can be replaced; report the count reduction")
    ap.add_argument("--out", default="build/puzzle_repair_round_102")
    args = ap.parse_args()
    cfg = load_config()
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    proposals = []
    con = sqlite3.connect(cfg.path("content_db").resolve().as_uri() + "?mode=ro", uri=True)
    try:
        for lang, spec in cfg.raw["export"]["targets"].items():
            src = frozen_path(cfg, lang)
            original = load_frozen(src)
            result, report = repair_frozen(con, lang, original,
                rules_by_level(cfg.raw["puzzle"], spec["levels"]), spec["natives"], blocklist_for(cfg, lang),
                allow_shortfall=args.allow_shortfall)
            dest = out / src.name
            dest.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
            proposals.append((src, dest, report))
            print(lang, json.dumps(report, ensure_ascii=False), flush=True)
    finally:
        con.close()
    if args.apply:
        for src, dest, report in proposals:
            if not report["retired"] and not report.get("bonus_updates"):
                continue
            backup = out / (src.name + ".before")
            if not backup.exists():
                shutil.copyfile(src, backup)
            tmp = src.with_suffix(".repair.tmp")
            shutil.copyfile(dest, tmp)
            tmp.replace(src)
        print("Frozen files updated. Run export to publish the repaired set into content.db.")
    else:
        print("Dry run only. Inspect proposals, then use --apply.")


if __name__ == "__main__":
    main()
